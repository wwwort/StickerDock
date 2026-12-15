"""Check the public collection only. Never export a user's local library."""
import argparse
import hashlib
import stat
import sys
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from community_pack import LIMIT, check_image, check_label, parse_manifest, require

PACKS = ROOT / "community/packs"
EXPORT = ROOT / "work/community"


def manifest(raw):
    return parse_manifest(raw)["items"]


def check_plain(path):
    mode = path.lstat()
    require(not stat.S_ISLNK(mode.st_mode) and
            not getattr(mode, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            "不能使用软链接或目录联接")


def read_pack(folder, seen):
    check_label(folder.name)
    check_plain(folder)
    require(folder.is_dir(), "每个包须为独立目录")
    paths = {}
    size = 0
    for path in folder.iterdir():
        check_plain(path)
        require(path.is_file(), "包中不能包含子目录或特殊文件")
        size += path.stat().st_size
        require(size <= LIMIT, "含清单共限 14 MiB")
        paths[path.name] = path
    require("group.json" in paths and paths["group.json"].stat().st_size <= 256 * 1024,
            "需要不超过 256 KiB 的 group.json")
    files = {"group.json": paths["group.json"].read_bytes()}
    items = manifest(files["group.json"])
    require(set(paths) == set(items) | {"group.json"}, "实际文件与清单不完全一致")
    for name in sorted(items):
        raw = paths[name].read_bytes()
        check_image(name, raw)
        digest = hashlib.sha256(raw).digest()
        require(digest not in seen, f"{name} 与 {seen.get(digest)} 重复")
        seen[digest] = f"{folder.name}/{name}"
        files[name] = raw
    return files


def build(packs=PACKS, output=None):
    check_plain(packs.parent)
    check_plain(packs)
    seen = {}
    for folder in sorted(packs.iterdir()):
        files = read_pack(folder, seen)
        if output:
            output.mkdir(parents=True, exist_ok=True)
            check_plain(output)
            path = output / (folder.name + ".zip")
            if path.exists() or path.is_symlink():
                check_plain(path)
            with zipfile.ZipFile(path, "w") as z:
                if folder.name == "hello" and parse_manifest(files["group.json"])["license"] == "MIT":
                    z.comment = (ROOT / "LICENSE").read_bytes()
                for name, raw in files.items():
                    z.writestr(zipfile.ZipInfo(f"{folder.name}/{name}"), raw)
        print(folder.name, len(files) - 1, "张")
    require(seen, "社区库为空")
    return len(seen)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", action="store_true", help="另存到 work/community/<slug>.zip")
    try:
        print("通过", build(output=EXPORT if parser.parse_args().zip else None), "张。仍需人工确认授权及画面隐私。")
    except (ValueError, OSError, Image.DecompressionBombError) as exc:
        raise SystemExit(str(exc))
