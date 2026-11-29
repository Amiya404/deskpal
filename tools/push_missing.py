"""把本地相对 GitHub 缺失/变更的文件一次性补上去（一个提交）。"""
import base64
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upload_github import GitHub  # noqa: E402

TOKEN = os.environ["GITHUB_TOKEN"]
OWNER, REPO = "Amiya404", "deskpal"
ROOT = r"C:\Users\maxdu\Documents\deepseek-harness\default-workspace\deskpal"
SKIP_DIRS = {".git", "dist", "runtime", "__pycache__", "tools/ffmpeg", "tools/_promo_frames"}
SKIP_EXT = {".mp4", ".pyc", ".log"}
MAX_MB = 40


def blob_sha(data):
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def main():
    gh = GitHub(TOKEN)
    head = gh.request("GET", "/repos/%s/%s/git/ref/heads/main" % (OWNER, REPO))["object"]["sha"]
    commit = gh.request("GET", "/repos/%s/%s/commits/%s" % (OWNER, REPO, head))
    tree_sha = commit["commit"]["tree"]["sha"]
    tree = gh.request("GET", "/repos/%s/%s/git/trees/%s?recursive=1" % (OWNER, REPO, tree_sha))
    remote = {t["path"]: t["sha"] for t in tree["tree"] if t["type"] == "blob"}
    print("远端文件", len(remote), "HEAD", head[:8])

    todo = []
    for base, dirs, names in os.walk(ROOT):
        rel_base = os.path.relpath(base, ROOT).replace("\\", "/")
        dirs[:] = [
            d for d in dirs
            if d not in (".git", "dist", "runtime", "__pycache__")
            and not d.startswith("profile-github")
            and not (rel_base == "tools" and d == "ffmpeg")
            and not (rel_base == "tools" and d.startswith("_"))
        ]
        for name in names:
            full = os.path.join(base, name)
            rel = os.path.relpath(full, ROOT).replace("\\", "/")
            if os.path.splitext(name)[1].lower() in SKIP_EXT:
                continue
            if rel in ("error.log", "config.json", "portable.flag"):
                continue
            size = os.path.getsize(full)
            if size > MAX_MB * 1048576:
                print("跳过(过大)", rel)
                continue
            data = open(full, "rb").read()
            if remote.get(rel) == blob_sha(data):
                continue
            todo.append((rel, data))
    print("待推送", len(todo))
    for rel, data in todo:
        print("  +", rel, round(len(data) / 1024), "KB")

    if not todo:
        print("已经一致，不需要推送")
        return

    entries = []
    for rel, data in todo:
        blob = gh.request(
            "POST", "/repos/%s/%s/git/blobs" % (OWNER, REPO),
            {"content": base64.b64encode(data).decode("ascii"), "encoding": "base64"},
        )
        entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        print("  blob ok", rel)

    new_tree = gh.request(
        "POST", "/repos/%s/%s/git/trees" % (OWNER, REPO),
        {"base_tree": tree_sha, "tree": entries},
    )
    new_commit = gh.request(
        "POST", "/repos/%s/%s/git/commits" % (OWNER, REPO),
        {"message": "chore: 同步最新文件（卡池面板、宣传物料、文案清单）", "tree": new_tree["sha"], "parents": [head]},
    )
    gh.request(
        "PATCH", "/repos/%s/%s/git/refs/heads/main" % (OWNER, REPO), {"sha": new_commit["sha"]}
    )
    print("完成 commit", new_commit["sha"][:8])


if __name__ == "__main__":
    main()
