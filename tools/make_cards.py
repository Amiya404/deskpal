"""生成视频用的片头/片尾卡片。"""
import os

from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1280, 720
BG = (20, 23, 31)
ACCENT = (126, 222, 206)
TEXT = (236, 242, 250)
MUTED = (150, 165, 185)


def font(size, bold=False):
    name = "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc"
    try:
        return ImageFont.truetype(name, size)
    except Exception:
        return ImageFont.load_default()


def card(title, subtitle, note, out, sticker=None):
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # 背景光
    for r in range(560, 0, -4):
        alpha = int(24 * (1 - r / 560))
        draw.ellipse([W // 2 - r, H // 2 - r, W // 2 + r, H // 2 + r], fill=(BG[0] + alpha // 3, BG[1] + alpha // 2, BG[2] + alpha // 2))

    size = 96
    while size > 28:
        f_title = font(size, True)
        if draw.textlength(title, font=f_title) <= W - 140:
            break
        size -= 4
    else:
        f_title = font(28, True)
    f_sub = font(34)
    f_note = font(24)

    tw = draw.textlength(title, font=f_title)
    draw.text(((W - tw) / 2, 190), title, font=f_title, fill=TEXT)

    sw = draw.textlength(subtitle, font=f_sub)
    draw.text(((W - sw) / 2, 320), subtitle, font=f_sub, fill=ACCENT)

    nw = draw.textlength(note, font=f_note)
    draw.text(((W - nw) / 2, 400), note, font=f_note, fill=MUTED)

    if sticker and os.path.isfile(sticker):
        art = Image.open(sticker).convert("RGBA")
        ratio = min(260 / art.width, 230 / art.height)
        art = art.resize((int(art.width * ratio), int(art.height * ratio)), Image.LANCZOS)
        img.paste(art, ((W - art.width) // 2, H - art.height - 14), art)

    img.save(out)
    print("card", out)


def main():
    sticker = os.path.join(BASE, "skins", "closure", "stickers", "sold_out_cut.png")
    card("DeskPal", "可露希尔的桌面小精灵", "Windows · 解压即用 · 免安装", os.path.join(BASE, "docs", "card_intro.png"), sticker)
    card("github.com/Amiya404/deskpal", "代码 MIT · 素材版权归鹰角", "点个星星支持一下~", os.path.join(BASE, "docs", "card_outro.png"))


if __name__ == "__main__":
    main()
