"""Prepare a local snapshot. Only a one-use confirmation can submit that exact snapshot."""
import base64
import hashlib
import io
import json
from pathlib import Path
import secrets
import threading
import time
import zipfile

from community_pack import LIMIT, check_image, check_label, parse_manifest, require

_gate = threading.Lock()
_drafts = {}
_TTL = 15 * 60


def prepare(root, gallery, request):
    slug = request.get("slug", "")
    require(isinstance(slug, str), "请填写包标识")
    check_label(slug)
    fields = ("group", "source", "page", "author", "credit", "license")
    doc = {k: request.get(k, "") for k in fields}
    doc["items"] = {}
    ids = request.get("ids")
    require(isinstance(ids, list) and 1 <= len(ids) <= 100 and
            all(isinstance(x, str) for x in ids) and len(set(ids)) == len(ids),
            "请选择 1 至 100 张不同的图")
    root = Path(root).resolve()
    files, seen = {}, set()
    total = 0
    for number, key in enumerate(ids, 1):
        row = gallery.byid.get(key)
        require(row is not None, "有图片已不在图库中，请重选")
        path = (root / row["path"]).resolve(strict=True)
        require(root in path.parents and path.is_file(), "图片必须在图库内")
        total += path.stat().st_size
        require(total <= LIMIT, "每包限 14 MiB，请减少选图或分批提交")
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        require(digest == row["sha256"] and digest not in seen, "有图片重复或原件已修改，请重新导入")
        seen.add(digest)
        name = "sticker-%03d." % number + row["format"].lower()
        try:
            check_image(name, raw)
        except (OSError, ValueError, KeyError) as exc:
            raise ValueError(f"第 {number} 张图片未通过格式或隐私检查，请检查 EXIF、注释或动图格式") from exc
        # Deliberately omit private filenames, local IDs, personal marks, source paths and analytics.
        item = {k: row[k] for k in ("tags", "description", "scene", "text") if row.get(k)}
        for k in ("characters", "bands"):
            values = [v for v in row.get(k, []) if v and v != "未知"]
            if values:
                item[k] = values
        doc["items"][name] = item
        files[name] = raw
    manifest = (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode()
    require(len(manifest) <= 256*1024 and total + len(manifest) <= LIMIT, "含清单超过容量，请分包")
    parse_manifest(manifest)
    files["group.json"] = manifest
    return slug, files, doc


def package(slug, files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, raw in files.items():
            z.writestr(zipfile.ZipInfo(slug + "/" + name), raw)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def handle(root, gallery, request):
    op = request.get("op")
    if op == "preview":
        slug, files, doc = prepare(root, gallery, request)
        token = secrets.token_urlsafe(32)
        with _gate:
            _drafts.clear()
            _drafts[token] = (time.monotonic() + _TTL, slug, files, doc["group"], None)
        return dict(ticket=token, slug=slug, manifest=doc, size=sum(map(len, files.values())))
    token = request.get("ticket")
    with _gate:
        entry = _drafts.get(token) if isinstance(token, str) else None
        require(entry and entry[0] > time.monotonic(), "预览已失效或已提交，请重新预览")
        expires, slug, files, group, login = entry
        if op == "cancel":
            del _drafts[token]
            return True
        if op == "download":
            return dict(data=package(slug, files))
        if op == "publish":
            require(login and request.get("login") == login and request.get("rights") is True
                    and request.get("public") is True, "请核对账号、分发授权和公开范围")
            del _drafts[token]
    import community_github
    if op == "identify":
        login = community_github.identity()
        with _gate:
            require(token in _drafts, "请重新预览")
            _drafts[token] = (expires, slug, files, group, login)
        return dict(login=login)
    require(op == "publish", "未知投稿操作")
    return dict(url=community_github.submit(login, slug, files, group))
