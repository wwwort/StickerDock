"""Publish a reviewed community pack via the user's GitHub CLI. No checkout or token handling."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import time

from community_pack import LIMIT, check_label, parse_manifest, require

UPSTREAM = "wwwort/StickerDock"
REPO_ID = 1496382233
API = "repos/" + UPSTREAM


def _cli():
    # Do not resolve an executable from the working directory or a modified PATH.
    if os.name == "nt":
        paths = [Path(os.environ[key]) / part / "GitHub CLI" / "gh.exe"
                 for key, part in (("ProgramFiles", ""), ("LOCALAPPDATA", "Programs"),
                                   ("ProgramFiles(x86)", "")) if os.environ.get(key)]
    else:
        paths = map(Path, ("/usr/bin/gh", "/usr/local/bin/gh", "/opt/homebrew/bin/gh"))
    for path in paths:
        if path.is_absolute() and path.is_file():
            return path
    raise ValueError("请先安装 GitHub CLI 并运行 gh auth login 登录 github.com，也可以先导出 ZIP。")


def _api(endpoint, payload=None, *, missing=False):
    cli = _cli()
    cmd = [str(cli), "api", "--hostname", "github.com", endpoint]
    data = b""
    if payload is not None:
        cmd += ["--method", "POST", "--input", "-"]
        data = json.dumps(payload, ensure_ascii=False).encode("utf8")
    # Only use gh's own signed-in account. Do not inherit CI credentials or debug flags.
    keys = ("SYSTEMROOT", "WINDIR", "APPDATA", "LOCALAPPDATA", "USERPROFILE",
            "HOME", "XDG_CONFIG_HOME", "TEMP", "TMP", "HTTPS_PROXY", "NO_PROXY")
    env = {k: os.environ[k] for k in keys if k in os.environ}
    env.update(GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1", NO_COLOR="1")
    try:
        result = subprocess.run(cmd, input=data, capture_output=True, cwd=cli.parent, env=env,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                timeout=75 if payload is not None else 20)
    except subprocess.TimeoutExpired:
        raise ValueError("GitHub 请求超时。") from None
    except OSError:
        raise ValueError("无法启动 GitHub CLI，请检查安装。") from None
    if result.returncode:
        if missing and b"HTTP 404" in result.stderr:
            return None
        raise ValueError("GitHub 请求失败，请检查网络、gh auth status 和仓库权限。")
    try:
        response = json.loads(result.stdout)
    except (ValueError, RecursionError):
        raise ValueError("GitHub 响应无法解析。") from None
    require(isinstance(response, dict), "GitHub 响应异常。")
    return response


def _account():
    user = _api("user")
    require(isinstance(user.get("login"), str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,38}", user["login"])
            and isinstance(user.get("id"), int) and user["id"] > 0, "无法确认 GitHub 登录账号。")
    return user["login"], user["id"]


def identity():
    return _account()[0]


def _fork(login, uid):
    target = "repos/" + login + "/StickerDock"
    repo = _api(target, missing=True)
    if repo is None:
        try:
            _api(API + "/forks", {"default_branch_only": True})
            for delay in (1, 2, 3, 4):
                time.sleep(delay)
                repo = _api(target, missing=True)
                if repo is not None:
                    break
            require(repo is not None, "Fork 尚未就绪。")
        except ValueError:
            raise ValueError("未确认 Fork，可能已在你的 GitHub 账号下创建。请检查后再试。") from None
    require(repo.get("full_name", "").lower() == target[6:].lower()
            and repo.get("fork") is True and repo.get("private") is False
            and repo.get("owner", {}).get("id") == uid
            and repo.get("source", {}).get("id") == REPO_ID
            and repo.get("permissions", {}).get("push") is True,
            "账号中的 StickerDock 不是可写的公开上游 Fork，已停止上传。")
    return target


def _sha(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{40}", value), "无法确认 GitHub 文件版本。")
    return value


def _publish(login, slug, files):
    current, uid = _account()
    require(current == login, "GitHub 登录账号已变更，请重新预览。")
    repo = _api(API)
    require(repo.get("id") == REPO_ID and repo.get("full_name") == UPSTREAM
            and repo.get("private") is False and not repo.get("archived"), "无法确认社区仓库。")
    commit = _api(API + "/commits/main")
    parent = _sha(commit["sha"])
    base = _sha(commit["commit"]["tree"]["sha"])
    folder = "community/packs/" + slug
    tree = _api(API + "/git/trees/" + base + "?recursive=1")
    require(tree.get("truncated") is False and tree["sha"] == base, "社区目录不完整，请稍后再试。")
    require(all(item["path"].lower() != folder for item in tree["tree"]), "该包名已经存在，请换一个目录名。")
    direct = repo.get("permissions", {}).get("push") is True
    target = API if direct else _fork(login, uid)
    branch = "pack-" + secrets.token_hex(8)
    author = {"name": login, "email": f"{uid}+{login}@users.noreply.github.com"}
    title = f"社区表情包 · {slug}"
    status = "部分文件可能已上传，尚未创建分支。"
    try:
        entries = []
        for name, raw in files.items():
            blob = _api(target + "/git/blobs", {"encoding": "base64",
                                                "content": base64.b64encode(raw).decode("ascii")})
            expected = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
            require(expected == blob["sha"], "图片校验失败。")
            entries.append({"path": folder + "/" + name, "mode": "100644", "type": "blob", "sha": expected})
        updated = _api(target + "/git/trees", {"base_tree": base, "tree": entries})
        created = _api(target + "/git/commits", {"message": title, "tree": _sha(updated["sha"]),
                                                "parents": [parent], "author": author, "committer": author})
        new_sha = _sha(created["sha"])
        status = f"分支 {branch} 可能已公开，请先到 GitHub 检查。"
        ref = "refs/heads/" + branch
        published = _api(target + "/git/refs", {"ref": ref, "sha": new_sha})
        require(published["ref"] == ref and published["object"]["sha"] == new_sha, "未确认新分支。")
        status = f"分支 {branch} 已公开，PR 状态未确认，请先检查。"
        pr = _api(API + "/pulls", {"title": title, "base": "main",
                                  "head": branch if direct else login + ":" + branch,
                                  "body": f"提交 {len(files)-1} 张表情。请核对 {folder}/group.json 中的来源、授权与署名。"})
        require(type(pr["number"]) is int and pr["number"] > 0, "未确认投稿编号。")
        return f"https://github.com/{UPSTREAM}/pull/{pr['number']}"
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        note = str(exc) if isinstance(exc, ValueError) else "GitHub 响应异常。"
        raise ValueError(status + note) from None


def submit(login, slug, files, group):
    """Upload only files from an explicitly confirmed, prevalidated snapshot."""
    require(isinstance(slug, str), "包目录名无效。")
    check_label(slug)
    require(isinstance(files, dict) and 2 <= len(files) <= 101, "请确认提交的文件。")
    files = files.copy()
    require(all(isinstance(x, bytes) for x in files.values()) and sum(map(len, files.values())) <= LIMIT
            and 0 < len(files.get("group.json", b"")) <= 256*1024, "请检查清单和文件大小。")
    doc = parse_manifest(files["group.json"])
    require(doc["group"] == group and set(files) == set(doc["items"]) | {"group.json"}, "文件与预览不一致。")
    try:
        return _publish(login, slug, files)
    except (KeyError, TypeError, AttributeError):
        raise ValueError("GitHub 响应异常，未确认投稿。") from None
