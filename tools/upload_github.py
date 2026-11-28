"""把 DeskPal 推上 GitHub（不依赖 git，直接走 REST API）。

这台机器 github.com 被 hosts 指到 127.0.0.1，所以这里用「固定 IP + SNI」直连，
只影响本脚本，不改系统设置。

用法：
    set GITHUB_TOKEN=github_pat_xxx
    python tools/upload_github.py --repo deskpal

token 需要：创建仓库 + 读写内容（fine-grained: Administration RW + Contents RW）
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import socket
import ssl
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API_HOST = "api.github.com"
API_IPS = [
    "140.82.112.6",
    "140.82.113.6",
    "140.82.114.6",
    "140.82.116.6",
]
SKIP_DIRS = {".git", "dist", "runtime", "__pycache__", ".idea", ".vscode"}
SKIP_PREFIX = ("profile-", "edge-", ".tmp")
SKIP_FILES = {"error.log", "config.json", "portable.flag"}


class GitHub:
    def __init__(self, token: str):
        self.token = token
        self.ip = None

    def _connect(self):
        ctx = ssl.create_default_context()
        last = None
        for ip in API_IPS:
            try:
                raw = socket.create_connection((ip, 443), timeout=10)
                tls = ctx.wrap_socket(raw, server_hostname=API_HOST)
                self.ip = ip
                return tls
            except Exception as exc:  # 换下一个 IP
                last = exc
        raise RuntimeError("连不上 GitHub API: %s" % last)

    def request(self, method: str, path: str, payload=None, timeout: int = 60):
        body = b""
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
        headers = [
            "%s %s HTTP/1.1" % (method, path),
            "Host: %s" % API_HOST,
            "User-Agent: DeskPal-Uploader",
            "Accept: application/vnd.github+json",
            "Authorization: Bearer %s" % self.token,
            "X-GitHub-Api-Version: 2022-11-28",
            "Connection: close",
        ]
        if body:
            headers.append("Content-Type: application/json")
            headers.append("Content-Length: %d" % len(body))
        request = ("\r\n".join(headers) + "\r\n\r\n").encode("utf-8") + body

        sock = self._connect()
        try:
            sock.sendall(request)
            chunks = []
            while True:
                chunk = sock.recv(65536)
                if not chunk:
                    break
                chunks.append(chunk)
        finally:
            sock.close()

        data = b"".join(chunks)
        head, _, rest = data.partition(b"\r\n\r\n")
        status_line = head.split(b"\r\n")[0].decode("latin-1")
        status = int(status_line.split()[1])
        if b"Transfer-Encoding: chunked" in head:
            rest = self._dechunk(rest)
        text = rest.decode("utf-8", "replace")
        if status >= 400:
            raise RuntimeError("%s %s -> %s %s" % (method, path, status, text[:400]))
        return json.loads(text) if text.strip() else {}

    @staticmethod
    def _dechunk(data: bytes) -> bytes:
        out = b""
        while data:
            line, _, data = data.partition(b"\r\n")
            if not line:
                break
            size = int(line.split(b";")[0], 16)
            if size == 0:
                break
            out += data[:size]
            data = data[size + 2:]
        return out


def collect_files():
    files = []
    for base, dirs, names in os.walk(ROOT):
        dirs[:] = [
            d for d in dirs if d not in SKIP_DIRS and not d.startswith(SKIP_PREFIX)
        ]
        for name in names:
            if name in SKIP_FILES or name.endswith(".pyc"):
                continue
            full = os.path.join(base, name)
            rel = os.path.relpath(full, ROOT).replace("\\", "/")
            files.append((rel, full))
    files.sort()
    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default="deskpal")
    parser.add_argument("--description", default="可露希尔的桌面小精灵：透明置顶桌宠，带番茄钟、系统状态与一键上号")
    parser.add_argument("--private", action="store_true")
    parser.add_argument("--branch", default="main")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        print("缺少 GITHUB_TOKEN 环境变量")
        return 1

    gh = GitHub(token)
    user = gh.request("GET", "/user")
    owner = user["login"]
    print("登录身份:", owner)

    try:
        repo = gh.request(
            "POST",
            "/user/repos",
            {
                "name": args.repo,
                "description": args.description,
                "private": bool(args.private),
                "auto_init": False,
                "has_issues": True,
                "has_wiki": False,
            },
        )
        print("仓库已创建:", repo["html_url"])
    except RuntimeError as exc:
        if "422" in str(exc):
            print("仓库已存在，直接往里写:", args.repo)
        else:
            raise

    branch = args.branch
    parent = None
    try:
        ref = gh.request("GET", "/repos/%s/%s/git/ref/heads/%s" % (owner, args.repo, branch))
        parent = ref["object"]["sha"]
        print("已有分支 %s，提交将追加在其上" % branch)
    except RuntimeError:
        # 空仓库：先用 Contents API 落一个 README，Git 才有初始提交
        seed = (
            "# DeskPal\n\n可露希尔的桌面小精灵。\n".encode("utf-8")
        )
        gh.request(
            "PUT",
            "/repos/%s/%s/contents/README.md" % (owner, args.repo),
            {
                "message": "chore: init repository",
                "content": base64.b64encode(seed).decode("ascii"),
                "branch": branch,
            },
        )
        ref = gh.request("GET", "/repos/%s/%s/git/ref/heads/%s" % (owner, args.repo, branch))
        parent = ref["object"]["sha"]
        print("空仓库已初始化")

    files = collect_files()
    total = sum(os.path.getsize(path) for _, path in files)
    print("文件数 %d，总大小 %.1f MB" % (len(files), total / 1048576))

    started = time.time()
    tree = []
    for index, (rel, full) in enumerate(files, 1):
        with open(full, "rb") as fh:
            content = base64.b64encode(fh.read()).decode("ascii")
        blob = gh.request(
            "POST",
            "/repos/%s/%s/git/blobs" % (owner, args.repo),
            {"content": content, "encoding": "base64"},
        )
        tree.append({"path": rel, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        if index % 25 == 0 or index == len(files):
            print("  已上传 %d/%d（%.0fs）" % (index, len(files), time.time() - started))

    root_tree = gh.request(
        "POST", "/repos/%s/%s/git/trees" % (owner, args.repo), {"tree": tree}
    )
    commit = gh.request(
        "POST",
        "/repos/%s/%s/git/commits" % (owner, args.repo),
        {
            "message": "feat: DeskPal 桌面小精灵 v1.0.0",
            "tree": root_tree["sha"],
            "parents": [parent] if parent else [],
        },
    )
    gh.request(
        "PATCH",
        "/repos/%s/%s/git/refs/heads/%s" % (owner, args.repo, args.branch),
        {"sha": commit["sha"], "force": True},
    )

    print("完成: https://github.com/%s/%s" % (owner, args.repo))
    return 0


if __name__ == "__main__":
    sys.exit(main())
