# DeskPal

素材来源于可露希尔卫戍协议个性包，不打卫戍还能看见可爱的可露希尔姐姐桌宠，不错吧。
作为罗德岛总工程师，那功能也是很多的。。
不会给你发垃圾牌，不会卡你盟约，非常可爱，非常实用，非常新鲜，非常美味

<img src="docs/V" width="200">

## 能干什么

- 戳她，嗯，就是戳她
- 专注：头顶一个倒计时条，25 分钟到点播庆祝动作，自动进 5 分钟休息，今天博士工作多久来着了？
- 公招算一下：勾标签，列出保底星级和可能出的人（数据来自 PRTS 的公招池）
- 卡池到哪天、活动到哪天：本地数据算倒计时
- 成就：七日同居、三十天不关机、摸鱼惯犯、熬夜冠军……
- 清灰：报一下 CPU 和内存（当然不会偷偷把你显卡卖了）
- 卫戍协议：找得到就帮你  明日方舟！！启动！！
- 还会一直更新的 嗯 我就是可露希尔

给点个小星星吧
## 跑起来

解压 `DeskPal-1.0.0-win64.zip`，双击 `start-deskpal.cmd`。不用装 Python，运行时打包在里面。

右键菜单里能换皮肤、开关机自启等等

## 换皮肤 / 改台词

- 皮肤：`skins/<id>/skin.json` 里写状态和帧目录，帧就是逐帧 PNG（带 alpha）
- 台词：`skins/closure/lines.json`，idle / click / focus / break / achieve 各一组
- 配置存在 `%APPDATA%\DeskPal\config.json`

## 数据从哪来

| 文件 | 生成方式 |
| --- | --- |
| `data/operators.json` | `python tools/fetch_prts.py`（PRTS Cargo API，公开招募池） |
| `data/banners.json` | `python tools/fetch_data.py`（游戏数据里的卡池时间） |
| `data/events.json` | 手填 |

## 授权

代码 MIT。角色素材版权归鹰角网络，仅供个人学习交流，别商用，不然把可露卖了都赔不起。详见 [NOTICE.md](NOTICE.md)。
