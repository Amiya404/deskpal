"""发布 v1.0.1：创建 release 并上传安装包（固定 IP 直连 uploads.github.com）。"""
import json
import os
import socket
import ssl
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upload_github import GitHub  # noqa: E402

TOKEN = os.environ["GITHUB_TOKEN"]
OWNER, REPO = "Amiya404", "deskpal"
TAG = "v1.0.2"
ASSET = r"C:\Users\maxdu\Documents\deepseek-harness\default-workspace\deskpal\dist\DeskPal-1.0.2-win64.zip"

BODY = """可露希尔桌面桌宠 1.0.2

## 这次加了什么

- **检查更新**：右键菜单里点「检查更新」，有新版本会弹台词提醒你，并把下载页打开
- 版本号写进 `VERSION`，更新检查走 GitHub API / jsDelivr / raw 三条路，哪条通走哪条

## 关于 1.0.0 / 1.0.1 的老用户

老版本里没有更新检查，所以**还得手动下这一次**。解压覆盖就行，配置在 `%APPDATA%\DeskPal`，不会丢。
从这版开始，以后有新版本她会自己提醒你。

## 下载

`DeskPal-1.0.2-win64.zip`，解压双击 `start-deskpal.cmd`，不用装 Python。

Windows 10 / 11 · 免安装

## 说明

同人作品，仅供娱乐，与鹰角网络无关。角色与美术素材版权归鹰角网络所有，请勿商用。
"""


def api():
    return GitHub(TOKEN)


def upload_asset(upload_url_base, asset_path):
    host = "uploads.github.com"
    ips = ["172.182.252.130", "140.82.112.6", "140.82.113.6"]
    ctx = ssl.create_default_context()
    sock = None
    last = None
    for ip in ips:
        try:
            raw = socket.create_connection((ip, 443), timeout=30)
            sock = ctx.wrap_socket(raw, server_hostname=host)
            break
        except Exception as exc:
            last = exc
    if sock is None:
        raise RuntimeError("uploads connect failed: %s" % last)

    size = os.path.getsize(asset_path)
    name = os.path.basename(asset_path)
    path = "%s?name=%s" % (upload_url_base, name)
    head = [
        "POST %s HTTP/1.1" % path,
        "Host: %s" % host,
        "User-Agent: DeskPal-Uploader",
        "Accept: application/vnd.github+json",
        "Authorization: Bearer %s" % TOKEN,
        "X-GitHub-Api-Version: 2022-11-28",
        "Content-Type: application/zip",
        "Content-Length: %d" % size,
        "Connection: close",
    ]
    sock.sendall(("\r\n".join(head) + "\r\n\r\n").encode())

    sent = 0
    started = time.time()
    last_report = 0
    with open(asset_path, "rb") as fh:
        while True:
            chunk = fh.read(1024 * 512)
            if not chunk:
                break
            sock.sendall(chunk)
            sent += len(chunk)
            pct = sent * 100 // size
            if pct >= last_report + 10:
                last_report = pct
                print("  上传 %d%% (%.0f MB) %.0fs" % (pct, sent / 1048576, time.time() - started), flush=True)

    data = b""
    while True:
        chunk = sock.recv(65536)
        if not chunk:
            break
        data += chunk
    sock.close()
    head_bytes, _, rest = data.partition(b"\r\n\r\n")
    status = int(head_bytes.split(b"\r\n")[0].split()[1])
    if b"transfer-encoding: chunked" in head_bytes.lower():
        out = b""
        while rest:
            line, _, rest = rest.partition(b"\r\n")
            if not line:
                break
            size = int(line.split(b";")[0], 16)
            if size == 0:
                break
            out += rest[:size]
            rest = rest[size + 2:]
        rest = out
    text = rest.decode("utf-8", "replace")
    if status >= 400:
        raise RuntimeError("upload -> %s %s" % (status, text[:400]))
    return json.loads(text)


def main():
    gh = api()

    # 已经存在就先删掉同名 release（保留 asset 下载量不重要）
    try:
        existing = gh.request("GET", "/repos/%s/%s/releases/tags/%s" % (OWNER, REPO, TAG))
        print("已存在 release", existing.get("id"), "先删除")
        gh.request("DELETE", "/repos/%s/%s/releases/%d" % (OWNER, REPO, existing["id"]))
    except RuntimeError:
        pass

    release = gh.request(
        "POST",
        "/repos/%s/%s/releases" % (OWNER, REPO),
        {
            "tag_name": TAG,
            "target_commitish": "main",
            "name": "DeskPal v1.0.2",
            "body": BODY,
            "draft": False,
            "prerelease": False,
        },
    )
    print("release", release["id"], release["html_url"])

    upload_url = release["upload_url"].split("{")[0]
    # 换成 uploads.github.com 的路径
    path = upload_url.split("uploads.github.com", 1)[-1]
    print("开始上传", os.path.getsize(ASSET) / 1048576, "MB")
    asset = upload_asset(path, ASSET)
    print("asset", asset["name"], asset["size"], asset["browser_download_url"])


if __name__ == "__main__":
    main()
