import base64
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import community_github
from community_pack import unpack
import submissions


class LocalDrafts(unittest.TestCase):
    def setUp(self):
        (ROOT / "work").mkdir(exist_ok=True)
        directory = tempfile.TemporaryDirectory(dir=ROOT / "work")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        sample = ROOT / "community/packs/hello"
        self.request = json.loads((sample / "group.json").read_text("utf8"))
        item = self.request.pop("items")["wow.png"]
        self.request.update(op="preview", ids=["local-id"], slug="sample")
        data = (sample / "wow.png").read_bytes()
        path = self.root / "personal-name.png"
        path.write_bytes(data)
        self.row = dict(item, path=path.name, sha256=hashlib.sha256(data).hexdigest(),
                        format="PNG", fav=True, count=33, owner="private-user", filename="private-title")
        self.gallery = SimpleNamespace(byid={"local-id": self.row})
        self.mock = patch.object(community_github, "_api", side_effect=AssertionError("network"))
        self.mock.start()
        self.addCleanup(self.mock.stop)
        self.addCleanup(submissions._drafts.clear)

    def handle(self, **kwargs):
        return submissions.handle(self.root, self.gallery, kwargs)

    def test_only_the_reviewed_payload(self):
        draft = self.handle(**self.request)
        ticket = draft["ticket"]
        payload = self.handle(op="download", ticket=ticket)
        rows = unpack(base64.b64decode(payload["data"]))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0]["name"], "sticker-001.png")
        for private in ["personal-name", "local-id", "private", "count", "fav", "sha256"]:
            self.assertNotIn(private, json.dumps(draft["manifest"]))
        self.row["scene"] = "changed"
        self.root.joinpath(self.row["path"]).write_bytes(b"changed")
        publish = dict(op="publish", login="demo", ticket=ticket, rights=True, public=True)
        with self.assertRaises(ValueError):
            self.handle(**publish)
        with patch.object(community_github, "identity", return_value="demo"):
            self.handle(op="identify", ticket=ticket)
        for override in [{"login": "someone"}, {"rights": False}, {"public": False}]:
            with self.assertRaises(ValueError):
                self.handle(**{**publish, **override})
        with patch.object(community_github, "submit", return_value="ok") as send:
            self.assertEqual(self.handle(**publish)["url"], "ok")
            files = send.call_args[0][2]
            self.assertEqual(files["sticker-001.png"], rows[0][1])
            self.assertEqual(json.loads(files["group.json"]), draft["manifest"])
            with self.assertRaises(ValueError):
                self.handle(**publish)
            send.assert_called_once()

    def test_invalid_or_cancelled(self):
        for override in [{"ids": []}, {"ids": ["missing"]}, {"slug": "../bad"},
                         {"author": "未知"}, {"page": "https://example.org/?token=abc"}]:
            with self.assertRaises(ValueError):
                self.handle(**{**self.request, **override})
        draft = self.handle(**self.request)
        self.handle(op="cancel", ticket=draft["ticket"])
        with self.assertRaises(ValueError):
            self.handle(op="download", ticket=draft["ticket"])
        self.row["sha256"] = "stale"
        with self.assertRaises(ValueError):
            self.handle(**self.request)


if __name__ == "__main__":
    unittest.main()
