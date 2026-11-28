# DeskPal

[![release](https://img.shields.io/github/v/release/Amiya404/deskpal?color=7edece)](https://github.com/Amiya404/deskpal/releases)
[![license](https://img.shields.io/github/license/Amiya404/deskpal?color=7edece)](LICENSE)
[![platform](https://img.shields.io/badge/platform-Windows-0078d4)](https://github.com/Amiya404/deskpal/releases)

卫戍的那个小可露希尔太可爱了，遂弄了个小可露希尔桌宠这样一天都能看着她在那晃，可爱的可露希尔姐姐让你心动了吗

<img src="docs/cover.png" width="280">

**下载**：[Releases](https://github.com/Amiya404/deskpal/releases) 里下 `DeskPal-1.0.0-win64.zip`，解压双击 `start-deskpal.cmd`，不用装 Python。

## 能干什么

- 站在桌面上，透明背景，空白处能点穿到后面的窗口
- 戳她：换一套动作，冒一句话（台词是游戏里的原句）
- 专注：头顶一个倒计时条，25 分钟到点播庆祝动作，自动进 5 分钟休息，今天第几轮记着
- 公招算一下：勾标签，列出保底星级和可能出的人（数据来自 PRTS 的公招池）
- 卡池到哪天、活动到哪天：PRTS 数据算倒计时
- 成就：七日的坚守与陪伴、不可能的成就、我脸上有原石吗？、表演一个嘴冲泡面？
- 清灰：报一下 CPU 和内存
- 卫戍协议：找得到就帮你把明日方舟拉起来，找不到就说罗德岛炸了
- 心情、投喂咖啡、表情包、拖拽反应、系统事件（U 盘/电量/断网/音量）、陪伴日记

## 跑起来

解压 `DeskPal-1.0.0-win64.zip`，双击 `start-deskpal.cmd`。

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

## 授权

代码 MIT。角色素材版权归鹰角网络，仅供个人学习交流，别商用。详见 [NOTICE.md](NOTICE.md)。
