import json
import base64
import io
from unittest.mock import patch
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from PIL import Image, PngImagePlugin

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import community
from community_pack import unpack


class Community(unittest.TestCase):
    def setUp(self):
        (ROOT / "work").mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=ROOT / "work")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.packs = self.base / "packs"
        self.folder = self.packs / "hello"
        shutil.copytree(community.PACKS / "hello", self.folder)
        self.manifest = self.folder / "group.json"
        self.data = json.loads(self.manifest.read_text("utf8"))

    def save(self):
        self.manifest.write_text(json.dumps(self.data), encoding="utf8")

    def reject(self):
        with self.assertRaises((ValueError, OSError)):
            community.build(self.packs)

    def test_pack_only_and_repeatable(self):
        (self.base / "private.txt").write_text("private")
        output = self.base / "output"
        self.assertEqual(community.build(self.packs, output), 4)
        path = output / "hello.zip"
        before = path.read_bytes()
        self.assertEqual({row["name"] for row, _, _ in unpack(before)}, set(self.data["items"]))
        with zipfile.ZipFile(path) as z:
            self.assertIn(b"MIT License", z.comment)
            self.assertEqual(set(z.namelist()), {"hello/" + p.name for p in self.folder.iterdir()})
            for name in z.namelist():
                self.assertEqual(z.read(name), (self.packs / name).read_bytes())
        community.build(self.packs, output)
        self.assertEqual(before, path.read_bytes())

    def test_malformed_metadata(self):
        for field, value in [("license", "未知"), ("page", "https://user:pass@example.org/"),
                             ("author", r"C:\Users\example"), ("extra", "local")]:
            with self.subTest(field=field):
                original = self.manifest.read_bytes()
                self.manifest.write_text(json.dumps({**self.data, field: value}), "utf8")
                self.reject()
                self.manifest.write_bytes(original)
        self.data["items"]["../hello.png"] = self.data["items"].pop("hello.png")
        self.save()
        self.reject()
        with self.assertRaises(ValueError):
            community.manifest(b'{"group":"a","group":"b"}')

    def test_unlisted_missing_and_duplicate(self):
        stray = self.folder / "notes.txt"
        stray.write_text("local")
        self.reject()
        stray.unlink()
        shutil.copytree(self.folder, self.packs / "another")
        self.reject()
        (self.folder / "ok.png").unlink()
        self.reject()

    def test_offline_zip_import(self):
        import server, catalog
        out = self.base / "output"
        community.build(self.packs, out)
        archive = (out / "hello.zip").read_bytes()
        request = {"data": base64.b64encode(archive).decode()}
        with patch.object(server, "ROOT", self.base), patch.object(catalog, "ROOT", self.base):
            gallery = server.Gallery(use_model=False)
            result = gallery.add_pack(request)
            self.assertEqual(len(result["items"]), 4)
            self.assertEqual(result["items"][0]["license"], "MIT")
            self.assertEqual(gallery.add_pack(request)["skipped"], 4)
            self.assertEqual(len(server.Gallery(use_model=False).imports), 4)
            bad = io.BytesIO(archive)
            with zipfile.ZipFile(bad, "a") as z:
                z.writestr("hello/../outside.png", b"bad")
            with self.assertRaises(ValueError):
                gallery.add_pack({"data": base64.b64encode(bad.getvalue()).decode()})
            self.assertEqual(len(gallery.imports), 4)

    def test_content_and_privacy(self):
        image = Image.new("RGB", (16, 16), "green")
        target = self.folder / "night.png"
        image.save(target, format="JPEG")
        self.reject()
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text("Comment", "private")
        image.save(target, pnginfo=metadata)
        self.reject()
        target.write_bytes(b"broken")
        self.reject()

    def test_other_formats_and_motion(self):
        image = Image.new("RGB", (16, 16), "green")
        for name in ("ok.jpg", "ok.webp", "ok.gif"):
            image.save(self.folder / name)
            self.data["items"][name] = self.data["items"]["ok.png"]
        image.save(self.folder / "ok.gif", save_all=True, duration=120,
                   append_images=[Image.new("RGB", (16, 16), "blue")])
        self.save()
        output = self.base / "output"
        self.assertEqual(community.build(self.packs, output), 7)
        rows = unpack((output / "hello.zip").read_bytes())
        self.assertEqual([row["name"] for row, _, meta in rows if meta["frames"] > 1], ["ok.gif"])


if __name__ == "__main__":
    unittest.main()
