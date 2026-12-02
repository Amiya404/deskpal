"""生成 v1.0.3 各功能介绍图（6 张，统一深色风格）。"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

BASE = r"C:\Users\maxdu\Documents\deepseek-harness\default-workspace\deskpal"
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, "tools"))
import make_cover2 as m  # noqa: E402  (bg/pet/font/sticker)

DOCS = os.path.join(BASE, "docs")
W, H = 1280, 720
ACCENT = (126, 222, 206)
TEXT = (238, 244, 252)
MUTED = (146, 162, 182)
GOLD = (255, 199, 120)


def title_block(img, tag, title, desc):
    d = ImageDraw.Draw(img)
    d.rectangle([84, 96, 84 + 46, 102], fill=ACCENT)
    d.text((84, 116), tag, font=m.font(21), fill=ACCENT)
    d.text((84, 150), title, font=m.font(46, True), fill=TEXT)
    if desc:
        d.text((84, 214), desc, font=m.font(22), fill=MUTED)
    return img


def base():
    return m.bg().convert("RGBA")


def pet(clip, idx, h):
    return m.pet(clip, idx, h)


def save(img, name):
    img.convert("RGB").save(os.path.join(DOCS, name))
    print("saved", name)


# 1 龙门币
def feat_lmd():
    img = base()
    img = title_block(img, "新功能 · 经济系统", "专注就能赚龙门币", "每 10 分钟 3 币，攒着买咖啡")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([84, 290, 460, 350], radius=18, fill=(26, 30, 40))
    d.text((108, 302), "龙门币 ×0", font=m.font(32, True), fill=GOLD)
    d.text((108, 348), "10分钟→3 · 25分钟→7 · 45分钟→13 · 60分钟→18", font=m.font(17), fill=MUTED)
    p = pet("celebrate", 3, 330)
    img.alpha_composite(p, (W - p.width - 60, H - p.height - 30))
    save(img, "feat_1_龙门币.png")


# 2 咖啡店
def feat_coffee():
    img = base()
    img = title_block(img, "新功能 · 咖啡店", "8 种咖啡 + 隐藏款", "每种都有专属台词，买咖啡涨心情")
    d = ImageDraw.Draw(img)
    menu = [
        ("冰美式", 9), ("小黄油拿铁", 9), ("橙C美式", 9), ("热可可", 9),
        ("卡布奇诺", 9), ("鸳鸯奶茶", 9), ("崂山白花蛇草水", 9), ("可可可露手冲咖啡", 99),
    ]
    x0, y0 = 84, 300
    for i, (name, price) in enumerate(menu):
        col, row = i % 2, i // 2
        x = x0 + col * 300
        y = y0 + row * 58
        d.rounded_rectangle([x, y, x + 280, y + 48], radius=12, fill=(31, 35, 46))
        d.text((x + 16, y + 10), name, font=m.font(20, True), fill=TEXT)
        d.text((x + 200, y + 12), "%d 币" % price, font=m.font(18), fill=GOLD if price > 9 else ACCENT)
    p = pet("happy", 4, 300)
    img.alpha_composite(p, (W - p.width - 40, H - p.height - 20))
    save(img, "feat_2_咖啡店.png")


# 3 成就面板（真实渲染）
def feat_ach():
    import achpanel
    items = [
        ("week", "七日的坚守与陪伴", "连续打开 7 天", True),
        ("poke100", "我脸上有原石吗？", "单日被戳 100 次", True),
        ("first_focus", "还真是博士", "完成第一次专注", True),
        ("focus100", "巴别塔的老工作狂", "累计专注 100 分钟", False),
        ("pour_over", "可可可露手冲咖啡", "买一杯手冲咖啡", False),
    ]
    ap = achpanel.AchievementsPanel()
    ap.items = items
    img = ap._image().convert("RGBA")
    canvas = base()
    img2 = img.resize((460, int(img.height * 460 / img.width)), Image.LANCZOS)
    canvas.alpha_composite(img2, (W - img2.width - 50, (H - img2.height) // 2))
    canvas = title_block(canvas, "新功能 · 成就面板", "成就一览无余", "已解锁亮色，未解锁显示？？？")
    save(canvas, "feat_3_成就面板.png")


# 4 全屏让位
def feat_fullscreen():
    img = base()
    img = title_block(img, "新功能 · 全屏让位", "全屏时自动退下", "打游戏 / 看视频不再被挡，默认关")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([84, 300, 500, 360], radius=18, fill=(26, 30, 40))
    d.text((108, 312), "全屏时自动让位  ✓", font=m.font(28, True), fill=ACCENT)
    # 半透明“全屏程序”示意 + 藏在下面的小人
    d.rectangle([560, 300, 1190, 640], fill=(20, 24, 34, 220))
    d.text((600, 330), "全屏程序", font=m.font(22), fill=MUTED)
    p = pet("idle", 6, 260)
    img.alpha_composite(p, (700, H - p.height - 20))
    save(img, "feat_4_全屏让位.png")


# 5 专注时长 + 报告
def feat_focus():
    img = base()
    img = title_block(img, "新功能 · 专注升级", "时长自选 + 专注报告", "10/15/25/45/60 分钟，还能看统计")
    d = ImageDraw.Draw(img)
    for i, m2 in enumerate((10, 15, 25, 45, 60)):
        x = 84 + i * 130
        d.rounded_rectangle([x, 300, x + 116, 356], radius=16, fill=(31, 35, 46) if m2 != 25 else (126, 222, 206, 60))
        d.text((x + 22, 312), "%d 分钟" % m2, font=m.font(24, True), fill=ACCENT if m2 == 25 else TEXT)
    d.rounded_rectangle([84, 390, 620, 470], radius=18, fill=(26, 30, 40))
    d.text((108, 404), "本周专注 12 次 · 共 5 小时 30 分", font=m.font(26, True), fill=TEXT)
    d.text((108, 444), "陪伴 23 天 · 最长连续 4 天", font=m.font(20), fill=MUTED)
    p = pet("idle", 10, 330)
    img.alpha_composite(p, (W - p.width - 50, H - p.height - 20))
    save(img, "feat_5_专注.png")


# 6 主动提醒
def feat_remind():
    img = base()
    img = title_block(img, "新功能 · 主动提醒", "卡池 / 活动到期主动喊你", "不用自己去右键翻，她到点弹气泡")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([84, 320, 720, 400], radius=16, fill=(26, 30, 40))
    d.text((108, 338), "『XXX』还有 2 小时就过期了，博士不要忘了抽啊？", font=m.font(24, True), fill=TEXT)
    d.text((108, 372), "什么，没玉？想要可露希尔大减价吗", font=m.font(20), fill=MUTED)
    p = pet("think_idle", 0, 320) if m.pet("think_idle", 0, 320) else pet("idle", 0, 320)
    img.alpha_composite(p, (W - p.width - 50, H - p.height - 20))
    save(img, "feat_6_主动提醒.png")


def main():
    feat_lmd()
    feat_coffee()
    feat_ach()
    feat_fullscreen()
    feat_focus()
    feat_remind()
    print("done")


if __name__ == "__main__":
    main()
