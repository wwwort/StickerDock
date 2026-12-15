"""Read a bounded community zip in memory. No archive names become filesystem paths."""
import io
import json
import re
import stat
from urllib.parse import urlsplit
import zipfile
import zlib

from PIL import Image
from media import info

LIMIT = 14 * 1024**2
FORMATS = {"png": "PNG", "jpg": "JPEG", "jpeg": "JPEG", "webp": "WEBP", "gif": "GIF"}
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?")
RESERVED = re.compile(r"con|prn|aux|nul|com[1-9]|lpt[1-9]")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def check_label(label):
    require(LABEL.fullmatch(label) and not RESERVED.fullmatch(label), "请使用小写字母、数字和连字符，避开系统保留名")


def unique(pairs):
    require(len(pairs) == len(dict(pairs)), "清单重复字段")
    return dict(pairs)


def check_text(value, field, limit=180):
    require(isinstance(value, str) and value.strip() and value.isprintable() and len(value) <= limit,
            f"{field} 需为 1 至 {limit} 字的单行文本")
    require(not re.search(r"(?i)[a-z]:[\\]|/(users|home)/|file:/{2}|github_pat_|gh[pousr]_", value),
            f"{field} 可能包含本地路径或令牌")


def check_lists(row):
    for field in ("tags", "characters", "bands", "aliases"):
        if field in row:
            words = row[field]
            require(isinstance(words, list) and 1 <= len(words) <= 10, f"{field} 需含 1 至 10 项")
            for word in words:
                check_text(word, field, 64)


def parse_manifest(raw):
    data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    required = {"group", "author", "source", "page", "license", "credit", "items"}
    require(isinstance(data, dict) and required <= data.keys() <= required | {"characters", "bands"},
            "请检查顶层字段，参考 hello/group.json")
    for field in required - {"items"}:
        check_text(data[field], field, {"group": 36, "page": 600}.get(field, 180))
        require(data[field].strip().lower() not in {"未知", "unknown", "待确认", "n/a"}, f"请确认 {field}")
    page = urlsplit(data["page"])
    require(page.scheme == "https" and page.hostname and page.username is None and not page.query
            and "\\" not in data["page"] and " " not in data["page"], "请提供不含凭据和查询参数的 HTTPS 来源页")
    check_lists(data)
    items = data["items"]
    require(isinstance(items, dict) and 1 <= len(items) <= 100, "每包需要 1 至 100 张图")
    fields = {"tags", "description", "scene"}
    for name, row in items.items():
        stem, _, ext = name.rpartition(".")
        check_label(stem)
        require(ext in FORMATS, "仅支持 png、jpg、jpeg、gif、webp")
        require(isinstance(row, dict) and fields <= row.keys() <= fields | {"text", "characters", "bands", "aliases", "pick"},
                f"{name} 请检查单图字段")
        check_lists(row)
        for field in ("description", "scene", "text"):
            if field in row:
                check_text(row[field], field)
        require(isinstance(row.get("pick", False), bool), "pick 需为布尔值")
    return data


def check_image(name, raw):
    fmt = FORMATS[name.rsplit(".", 1)[1]]
    with Image.open(io.BytesIO(raw), formats=[fmt]) as image:
        require(image.format == fmt, f"{name} 格式与扩展名不符")
        image.verify()
    meta, _ = info(io.BytesIO(raw), True)
    require(meta["frames"] == 1 or fmt == "GIF", f"{name} 动图请用 GIF")
    with Image.open(io.BytesIO(raw)) as image:
        for frame in range(meta["frames"]):
            image.seek(frame)
            image.load()
            require(not ({"exif", "xmp", "comment", "photoshop", "iptc"} & image.info.keys())
                    and not getattr(image, "text", {}), f"{name} 请先清除 EXIF、文本和注释等附加信息")
    return meta


def unpack(raw):
    if not raw or len(raw) > 15*1024**2:
        raise ValueError('请选择不超过 15 MiB 的社区 ZIP')
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries = archive.infolist()
            if not 2 <= len(entries) <= 102 or sum(e.file_size for e in entries) > LIMIT:
                raise ValueError('每包最多 100 张，解压后最多 14 MiB')
            names = [e.filename for e in entries]
            folder = names[0].split('/')[0]
            check_label(folder)
            if len(set(names)) != len(names):
                raise ValueError('社区包目录名无效或文件重名')
            prefix = folder + '/'
            for e in entries:
                if (not e.filename.startswith(prefix) or e.orig_filename != e.filename
                        or e.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                        or stat.S_ISLNK(e.external_attr >> 16) or e.flag_bits & 1):
                    raise ValueError('请使用未经加密的原始社区包')
            manifest = prefix + 'group.json'
            if manifest not in names or archive.getinfo(manifest).file_size > 256*1024:
                raise ValueError('未找到有效的 group.json')
            doc = parse_manifest(archive.read(manifest))
            items = doc.pop('items')
            require(set(names) - {manifest, prefix} == set(prefix + k for k in items),
                    '压缩包内容与表情清单不一致')
            rows = []
            for name, item in items.items():
                details = dict(doc, **item, name=name)
                for field in ('characters','bands','aliases'):
                    details.setdefault(field, [])
                details.setdefault('text', '')
                content = archive.read(prefix + name)
                meta = check_image(name, content)
                rows.append((details, content, meta))
            return rows
    except (zlib.error, OSError, EOFError, UnicodeError, zipfile.BadZipFile, json.JSONDecodeError,
            RecursionError, NotImplementedError) as exc:
        raise ValueError('社区 ZIP 或图片损坏，请重新下载') from exc
