# DeskPal · 桌面小精灵

一个不依赖任何应用的 Windows 桌面宠物：**逐像素透明、始终置顶、点击穿透、可拖动**，
带番茄钟、系统状态、皮肤机制和台词库。

> 自带皮肤为《明日方舟》可露希尔的卫戍协议个性包，仅限个人娱乐使用，详见 [NOTICE.md](NOTICE.md)。

![screenshot](docs/screenshot.png)

## 功能

| 功能 | 说明 |
| --- | --- |
| 透明桌宠 | Win32 分层窗口逐像素透明，空白处完全穿透，不挡操作 |
| 拖动 | 按住小人拖动，位置写进配置 |
| 点击互动 | 随机动作 + 台词气泡（台词库按皮肤独立） |
| 待机台词 | 每 4–8 分钟自动说一句，可编辑 `lines.json` |
| 番茄钟 | 右键「开始专注」：头顶常驻倒计时进度条，专注中戳她会记「摸鱼次数」，完成后自动进入 5 分钟休息并统计今日轮次 |
| 系统状态 | 右键「想让总工程师给你清灰吗？」播报 CPU / 内存 |
| 皮肤 | `skins/` 下放一套帧图就能加新皮肤，右键切换（菜单里那颗 999 源石的皮肤是摆设） |
| 开机自启 | 右键开关，写入 `HKCU\...\Run` |
| 一键上号 | 右键「我去！我想打卫戍协议！」，自动找并启动明日方舟 / 鹰角启动器，找不到会提示 |
| 陪伴统计 | 右键「关于」看陪伴时长和被戳次数 |

## 使用

1. 解压 `DeskPal-1.0.0-win64.zip`
2. 双击 **`start-deskpal.cmd`**
3. 右键小人打开菜单；退出也在菜单里

不需要安装 Python，运行时已经打包在 `runtime/` 里。

## 从源码运行

```bat
pip install pillow
python pet.py
```

需要 Python 3.9+ 和 Pillow。

## 添加皮肤

```
skins/<id>/
  skin.json
  lines.json
  frames/<clip>/0000.png ...
```

`skin.json`：

```json
{
  "id": "my-skin",
  "name": "我的桌宠",
  "fps": 30,
  "scale": 1.0,
  "states": {
    "idle": "idle",
    "click": ["click_a", "click_b"],
    "focus": "work",
    "sleep": null
  },
  "clips": { "idle": {"loop": true}, "click_a": {"loop": false} },
  "bubbleWidth": 340
}
```

- `frames/<clip>` 里放同尺寸、带 alpha 的 PNG 序列（命名 `0000.png`、`0001.png`…）
- `states.idle` 空闲循环、`states.click` 点击动作池、`states.focus` 番茄钟循环、`states.sleep` 长时间无操作
- `lines.json`：`idle` / `click` / `focus` / `break` 四组台词

## 构建发布包

```bat
python tools/build_release.py --python-dir "C:\Python312"
```

会复制并裁剪一份 Python 运行时（只保留 Pillow），打包成 `dist/DeskPal-<version>-win64.zip`。

## 技术说明

- `UpdateLayeredWindow` 做逐像素 alpha；`WM_NCHITTEST` 按当前帧 alpha 返回 `HTTRANSPARENT` 实现点击穿透
- 帧按需解码 + 后台预取，30fps 下单帧渲染约 1ms
- 独立计时线程 + `timeBeginPeriod(1)`，避免 `WM_TIMER` 被 15.6ms 量化

## License

代码 MIT，素材见 [NOTICE.md](NOTICE.md)。
