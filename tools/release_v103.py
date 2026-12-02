"""发布 v1.0.3：创建 release 并上传安装包。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upload_github import GitHub  # noqa: E402
from release_v101 import upload_asset  # noqa: E402

TOKEN = os.environ["GITHUB_TOKEN"]
OWNER, REPO = "Amiya404", "deskpal"
TAG = "v1.0.3"
ASSET = r"C:\Users\maxdu\Documents\deepseek-harness\default-workspace\deskpal\dist\DeskPal-1.0.3-win64.zip"

BODY = """**直接下载**：[DeskPal-1.0.3-win64.zip](https://github.com/Amiya404/deskpal/releases/download/v1.0.3/DeskPal-1.0.3-win64.zip)（解压双击 `start-deskpal.cmd`，不用装 Python）

可露希尔桌宠又更新啦

先说结论：此版本泛用性贼高，整体评价为咖啡杯 ☕️

## 这次新增了什么

### 🪙 龙门币系统
专注就能赚：每 10 分钟 3 龙门币——一寸光阴一寸金，三寸光阴一个鑫。
余额直接显示在右键菜单最顶上。

### ☕ 咖啡店（8 种 + 隐藏款）
冰美式 / 小黄油拿铁 / 橙C美式 / 热可可 / 卡布奇诺 / 鸳鸯奶茶 / 崂山白花蛇草水 —— 各 9 币
**可可可露手冲咖啡 —— 99 币**，买下解锁隐藏成就。

每种咖啡都有专属台词，比如：
> 冰美式：「你知道吗博士~把冰美式撒电脑上比喝了它更提神哦~」

买咖啡还涨心情，攒币 → 买咖啡 → 解锁成就，是你的专注小助手吗。

### 🏆 成就面板
点「成就」不再是一句话气泡，改成一张卡片面板，列出 7 个成就：已解锁亮色 + 名称，没解锁的显示「？？？」+ 达成条件。

### 🖥 全屏自动让位
右键菜单新增「全屏时自动让位」开关——开启后，有程序全屏时她自动退到下面去，不挡你打游戏/看视频。默认关闭。

### ⏱ 专注时长自定义
现在能选 10 / 15 / 25 / 45 / 60 分钟。

### 📊 专注报告
右键「专注报告」，看本周专注几次、多少分钟、陪了你几天、最长连续几天。

### 🔔 卡池/活动主动提醒
卡池结束前 24 小时、2 小时，活动开始前 24 小时，她会主动弹气泡提醒你，不用自己去右键翻。

> 「『XX』还有 N 过期，博士不要忘了抽啊？什么，没玉？想要可露希尔大减价吗」

### 🎨 菜单美化
右键菜单换成深色主题：大字号、青色高亮、自定义勾选标记，和整体风格统一。

## 怎么更新
- 老用户：右键 → 「检查更新」，会提示新版本并打开下载页
- 新用户：直接下最新版

下载：
- GitHub：https://github.com/Amiya404/deskpal/releases/latest
- 蓝奏云：https://wwbkj.lanzouw.com/iFeDZ4i1pcub　密码 `hb5u`

---

同人作品，仅供娱乐，与鹰角网络无关。角色与美术素材版权归鹰角网络所有，请勿商用。
"""


def main():
    gh = GitHub(TOKEN)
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
            "name": "DeskPal v1.0.3",
            "body": BODY,
            "draft": False,
            "prerelease": False,
        },
    )
    print("release", release["id"], release["html_url"])

    path = "/repos/%s/%s/releases/%d/assets" % (OWNER, REPO, release["id"])
    print("上传", os.path.basename(ASSET), round(os.path.getsize(ASSET) / 1048576, 1), "MB")
    result = upload_asset(path, ASSET)
    print("asset", result["name"], result["size"], result["browser_download_url"])


if __name__ == "__main__":
    main()
