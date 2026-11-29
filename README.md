# DeskPal

> **最新版 v1.0.2** · [**点这里下载**](https://github.com/Amiya404/deskpal/releases/latest)
>
> 用过 1.0.0 / 1.0.1 的，手动下新版覆盖一下就行，配置在 `%APPDATA%\DeskPal`，不会丢。
> 从 1.0.2 开始，桌宠会自己检查更新，有新版会在气泡里提醒你。

[![release](https://img.shields.io/github/v/release/Amiya404/deskpal?color=7edece)](https://github.com/Amiya404/deskpal/releases)
[![license](https://img.shields.io/github/license/Amiya404/deskpal?color=7edece)](LICENSE)
[![platform](https://img.shields.io/badge/platform-Windows-0078d4)](https://github.com/Amiya404/deskpal/releases)

卫戍的那个小可露希尔太可爱了，遂弄了个小可露希尔桌宠这样一天都能看着她在那晃，可爱的可露希尔姐姐让你心动了吗

<p>
  <img src="docs/preview.gif" width="300">
  <img src="docs/shot_focus.png" width="240">
</p>

**下载**：[Releases](https://github.com/Amiya404/deskpal/releases/latest) 里下 `DeskPal-1.0.2-win64.zip`，解压双击 `start-deskpal.cmd`，不用装 Python。

## 能干什么

- 站在你桌面上，晃
- 戳她，嗯，就是戳她，跟你在卫戍协议里一样
- 专注：头顶一个倒计时条，25 分钟到点播庆祝动作，自动进 5 分钟休息，跟可露一起学习408
- 公招算一下：勾标签，列出保底星级和可能出的人（数据来自 PRTS 的公招池）
- 卡池到哪天、活动到哪天：PRTS 数据算倒计时
- 成就：七日的坚守与陪伴、不可能的成就、我脸上有原石吗？、表演一个嘴冲泡面？
- 清灰：报一下 CPU 和内存，不会把你显卡卖掉
- 卫戍协议：找得到就帮你 明日方舟 启动！！
- 心情、投喂咖啡、表情包、拖拽反应、系统事件（U 盘/电量/断网/音量）、陪伴日记

## 长这样

<img src="docs/shot_tools.png" width="720">

<p>
  <img src="docs/shot_feed.png" width="420">
</p>

## 跑起来

解压 `DeskPal-1.0.1-win64.zip`，双击 `start-deskpal.cmd`。

右键菜单里能换皮肤、开关机自启、看陪伴时长。

## 换皮肤 / 改台词

- 皮肤：`skins/<id>/skin.json` 里写状态和帧目录，帧就是逐帧 PNG（带 alpha）
- 台词：`skins/closure/lines.json`，idle / click / focus / break / achieve / feed / cold 等各一组
- 配置存在 `%APPDATA%\DeskPal\config.json`

## 数据从哪来

| 文件 | 生成方式 |
| --- | --- |
| `data/operators.json` | `python tools/fetch_prts.py`（PRTS Cargo API，公开招募池） |
| `data/gacha_prts.json` | `python tools/fetch_gacha.py`（PRTS 寻访一览，带 UP 干员） |
| `data/events_prts.json` | `python tools/fetch_events.py`（PRTS 活动一览） |
| `data/banners.json` | `python tools/fetch_data.py`（游戏数据里的卡池时间） |

启动时会自动刷新卡池和活动（12 小时一次），也可以右键「刷新卡池 / 活动」手动更新。

## 更新日志

**v1.0.2**（2026-11-30）
- 新增「检查更新」：右键菜单里点一下，有新版本会在气泡里提示，并打开下载页
- 修了点小毛病，版本号也写进 `VERSION` 文件了

**v1.0.1**（2026-11-29）
- 卡池面板：不再挤在气泡里，单独一个小面板，按结束时间排序，快结束的高亮
- 面板会浮在她头顶，贴屏幕边缘时自动收进来
- 启动 12 小时后自动刷新数据，右键也能手动刷

**v1.0.0**（2026-11-28）
- 第一个版本

## 授权

代码 MIT。角色素材版权归鹰角网络，仅供个人学习交流，别商用。详见 [NOTICE.md](NOTICE.md)。

---

<p align="center">
  <img src="docs/pets_strip.gif" width="620">
</p>
