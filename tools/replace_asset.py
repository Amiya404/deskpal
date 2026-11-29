"""静默替换 v1.0.2 的安装包附件（不改 release 标题和正文）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upload_github import GitHub  # noqa: E402
from release_v101 import upload_asset  # noqa: E402

TOKEN = os.environ["GITHUB_TOKEN"]
OWNER, REPO = "Amiya404", "deskpal"
TAG = "v1.0.2"
ASSET = r"C:\Users\maxdu\Documents\deepseek-harness\default-workspace\deskpal\dist\DeskPal-1.0.2-win64.zip"


def main():
    gh = GitHub(TOKEN)
    release = gh.request("GET", "/repos/%s/%s/releases/tags/%s" % (OWNER, REPO, TAG))
    for asset in release.get("assets", []):
        print("删除旧附件", asset["name"], asset["size"])
        gh.request("DELETE", "/repos/%s/%s/releases/assets/%d" % (OWNER, REPO, asset["id"]))

    path = "/repos/%s/%s/releases/%d/assets" % (OWNER, REPO, release["id"])
    print("上传", os.path.basename(ASSET), round(os.path.getsize(ASSET) / 1048576, 1), "MB")
    result = upload_asset(path, ASSET)
    print("完成", result["name"], result["size"])


if __name__ == "__main__":
    main()
