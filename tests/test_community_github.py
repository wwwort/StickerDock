"""No tests in this module contact GitHub or touch a working checkout."""
import base64
import hashlib
import json
from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import community_github as gh


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        self.files = {p.name: p.read_bytes() for p in (ROOT / "community/packs/hello").iterdir()}
        self.group = json.loads(self.files["group.json"])["group"]
        self.direct = True
        self.fork = None
        self.forked = False
        self.entries = []
        self.calls = []
        self.published = None
        self.fail_pr = False
        self.api = patch.object(gh, "_api", side_effect=self.request)
        self.api.start()
        self.addCleanup(self.api.stop)
        self.sleep = patch.object(gh.time, "sleep")
        self.sleep.start()
        self.addCleanup(self.sleep.stop)

    def request(self, endpoint, payload=None, *, missing=False):
        self.calls.append((endpoint, payload))
        other = "repos/tester/StickerDock"
        target = gh.API if self.direct else other
        if endpoint == "user":
            return {"login": "tester", "id": 39}
        if endpoint == gh.API:
            return {"full_name": gh.UPSTREAM, "id": gh.REPO_ID, "private": False,
                    "permissions": {"push": self.direct}}
        if endpoint == gh.API + "/commits/main":
            return {"sha": "a"*40, "commit": {"tree": {"sha": "b"*40}}}
        if endpoint == gh.API + "/git/trees/" + "b"*40 + "?recursive=1":
            return {"sha": "b"*40, "tree": self.entries, "truncated": False}
        if endpoint == other:
            self.assertTrue(missing)
            return self.fork
        if endpoint == gh.API + "/forks":
            self.forked = True
            self.fork = {"full_name": other[6:], "source": {"id": gh.REPO_ID}, "private": False,
                         "owner": {"id": 39}, "permissions": {"push": True}, "fork": True}
            return self.fork
        if endpoint == target + "/git/blobs":
            raw = base64.b64decode(payload["content"])
            self.assertIn(raw, self.files.values())
            return {"sha": hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()}
        if endpoint == target + "/git/trees":
            self.assertEqual(payload["base_tree"], "b"*40)
            self.assertEqual({x["path"] for x in payload["tree"]},
                             {"community/packs/replies/" + n for n in self.files})
            return {"sha": "c"*40}
        if endpoint == target + "/git/commits":
            self.assertEqual(payload["parents"], ["a"*40])
            self.assertEqual(payload["author"]["email"], "39+tester@users.noreply.github.com")
            return {"sha": "d"*40}
        if endpoint == target + "/git/refs":
            self.assertRegex(payload["ref"], "^refs/heads/pack-[a-f0-9]{16}$")
            self.published = payload["ref"].split("/")[-1]
            return {"ref": payload["ref"], "object": {"sha": "d"*40}}
        if endpoint == gh.API + "/pulls":
            self.assertEqual(payload["base"], "main")
            self.assertEqual(payload["head"], ("" if self.direct else "tester:") + self.published)
            if self.fail_pr:
                raise ValueError("GitHub 请求超时。")
            return {"number": 27}
        self.fail("Unexpected API request: " + endpoint)

    def send(self):
        return gh.submit("tester", "replies", self.files, self.group)

    def test_upstream_without_fork(self):
        self.assertEqual(self.send(), "https://github.com/wwwort/StickerDock/pull/27")
        self.assertFalse(self.forked)

    def test_fork_creation_and_reuse(self):
        self.direct = False
        self.assertTrue(self.send().endswith("/27"))
        self.assertTrue(self.forked)
        self.forked = False
        self.assertTrue(self.send().endswith("/27"))
        self.assertFalse(self.forked)

    def test_unrelated_fork_and_existing_folder(self):
        self.direct = False
        self.fork = {"full_name": "tester/StickerDock", "fork": True, "private": False,
                     "source": {"id": 42}, "owner": {"id": 39}}
        with self.assertRaisesRegex(ValueError, "Fork"):
            self.send()
        self.entries = [{"path": "community/packs/Replies"}]
        with self.assertRaisesRegex(ValueError, "已经存在"):
            self.send()
        self.assertFalse(any(body is not None for _, body in self.calls))

    def test_reject_changed_input_or_account(self):
        for slug, files in [("../replies", self.files), ("pack", {**self.files, "user.json": b"x"})]:
            with self.assertRaises(ValueError):
                gh.submit("tester", slug, files, self.group)
        self.assertEqual(self.calls, [])
        with self.assertRaisesRegex(ValueError, "账号已变更"):
            gh.submit("other", "pack", self.files, self.group)
        self.assertEqual(self.calls, [("user", None)])

    def test_partial_failure(self):
        self.fail_pr = True
        with self.assertRaisesRegex(ValueError, "已公开，PR 状态未确认"):
            self.send()
        self.assertIsNotNone(self.published)


class CliTests(unittest.TestCase):
    @patch.object(gh, "_cli", return_value=Path("gh.exe").resolve())
    @patch.object(gh.subprocess, "run")
    def test_stdin_payload_and_redacted_errors(self, run, _cli):
        run.return_value = CompletedProcess([], 0, b"{}", b"")
        gh._api("repos/test/example", {"content": "private-data"})
        call = run.call_args
        self.assertNotIn("private-data", str(call.args))
        self.assertNotIn("GH_TOKEN", call.kwargs["env"])
        self.assertEqual(json.loads(call.kwargs["input"]), {"content": "private-data"})
        run.return_value = CompletedProcess([], 1, b"private", b"private HTTP 404")
        self.assertIsNone(gh._api("repos/test/example", missing=True))
        with self.assertRaises(ValueError) as error:
            gh.identity()
        self.assertNotIn("private", str(error.exception))
        run.side_effect = TimeoutExpired("gh", 20)
        with self.assertRaisesRegex(ValueError, "超时"):
            gh.identity()


if __name__ == "__main__":
    unittest.main()
