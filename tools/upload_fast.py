"""GitHub 上传（快速版）：keep-alive + 多线程，几百个文件也能几十秒传完。"""
from __future__ import annotations

import base64
import json
import os
import socket
import ssl
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from upload_github import collect_files  # noqa: E402

API_HOST = "api.github.com"
API_IPS = ["140.82.112.6", "140.82.113.6", "140.82.114.6", "140.82.116.6"]
TOKEN = os.environ["GITHUB_TOKEN"]
OWNER = "Amiya404"
REPO = "deskpal"
BRANCH = "main"

local = threading.local()


class RateLimited(Exception):
    pass


class Conn:
    def __init__(self):
        self.sock = None

    def _open(self):
        ctx = ssl.create_default_context()
        last = None
        for ip in API_IPS:
            try:
                raw = socket.create_connection((ip, 443), timeout=20)
                self.sock = ctx.wrap_socket(raw, server_hostname=API_HOST)
                return
            except Exception as exc:
                last = exc
        raise RuntimeError("connect failed: %s" % last)

    def close(self):
        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None

    def request(self, method, path, payload=None):
        body = json.dumps(payload).encode() if payload is not None else b""
        for attempt in range(6):
            try:
                if self.sock is None:
                    self._open()
                head = [
                    "%s %s HTTP/1.1" % (method, path),
                    "Host: %s" % API_HOST,
                    "User-Agent: DeskPal-Uploader",
                    "Accept: application/vnd.github+json",
                    "Authorization: Bearer %s" % TOKEN,
                    "X-GitHub-Api-Version: 2022-11-28",
                    "Connection: keep-alive",
                ]
                if body:
                    head.append("Content-Type: application/json")
                    head.append("Content-Length: %d" % len(body))
                self.sock.sendall(("\r\n".join(head) + "\r\n\r\n").encode() + body)
                return self._read()
            except RateLimited:
                self.close()
                print("  触发二级限流，等 65 秒…", flush=True)
                time.sleep(65)
                if attempt == 5:
                    raise
            except Exception:
                self.close()
                if attempt == 5:
                    raise
                time.sleep(0.6)

    def _readline(self):
        data = b""
        while not data.endswith(b"\r\n"):
            chunk = self.sock.recv(1)
            if not chunk:
                raise ConnectionError("closed")
            data += chunk
        return data

    def _read(self):
        status_line = self._readline().decode("latin-1")
        status = int(status_line.split()[1])
        length = 0
        chunked = False
        while True:
            line = self._readline()
            if line in (b"\r\n", b"\n"):
                break
            key, _, value = line.decode("latin-1").partition(":")
            key = key.strip().lower()
            if key == "content-length":
                length = int(value.strip())
            elif key == "transfer-encoding" and "chunked" in value.lower():
                chunked = True
        if chunked:
            raw = b""
            while True:
                size_line = self._readline()
                size = int(size_line.strip().split(b";")[0], 16)
                if size == 0:
                    self._readline()
                    break
                remaining = size
                while remaining:
                    piece = self.sock.recv(min(65536, remaining))
                    if not piece:
                        raise ConnectionError("closed mid-chunk")
                    raw += piece
                    remaining -= len(piece)
                self._readline()
            body = raw
        elif length:
            body = b""
            while len(body) < length:
                piece = self.sock.recv(min(65536, length - len(body)))
                if not piece:
                    raise ConnectionError("closed mid-body")
                body += piece
        else:
            body = b""
        if status in (403, 429) and b"rate limit" in body.lower():
            raise RateLimited()
        if status >= 400:
            raise RuntimeError("%s %s -> %s %s" % ("?", "?", status, body[:300]))
        return json.loads(body.decode("utf-8")) if body.strip() else {}


def get_conn():
    conn = getattr(local, "conn", None)
    if conn is None:
        conn = Conn()
        local.conn = conn
    return conn


def main():
    files = collect_files()
    total = sum(os.path.getsize(p) for _, p in files)
    print("文件 %d 个，%.1f MB" % (len(files), total / 1048576), flush=True)

    head = get_conn()
    ref = head.request("GET", "/repos/%s/%s/git/ref/heads/%s" % (OWNER, REPO, BRANCH))
    parent = ref["object"]["sha"]
    print("父提交", parent[:8], flush=True)

    done = [0]
    lock = threading.Lock()

    def upload(item):
        rel, full = item
        time.sleep(0.25)
        with open(full, "rb") as fh:
            content = base64.b64encode(fh.read()).decode("ascii")
        blob = get_conn().request(
            "POST",
            "/repos/%s/%s/git/blobs" % (OWNER, REPO),
            {"content": content, "encoding": "base64"},
        )
        with lock:
            done[0] += 1
            if done[0] % 25 == 0:
                print("  %d/%d" % (done[0], len(files)), flush=True)
        return {"path": rel, "mode": "100644", "type": "blob", "sha": blob["sha"]}

    started = time.time()
    with ThreadPoolExecutor(max_workers=2) as pool:
        tree = list(pool.map(upload, files))
    print("blob 完成，用时 %.0fs" % (time.time() - started), flush=True)

    root = get_conn().request(
        "POST", "/repos/%s/%s/git/trees" % (OWNER, REPO), {"tree": tree}
    )
    commit = get_conn().request(
        "POST",
        "/repos/%s/%s/git/commits" % (OWNER, REPO),
        {"message": "feat: DeskPal 桌面小精灵 v1.0.0", "tree": root["sha"], "parents": [parent]},
    )
    get_conn().request(
        "PATCH",
        "/repos/%s/%s/git/refs/heads/%s" % (OWNER, REPO, BRANCH),
        {"sha": commit["sha"], "force": True},
    )
    print("完成: https://github.com/%s/%s" % (OWNER, REPO), flush=True)


if __name__ == "__main__":
    main()
