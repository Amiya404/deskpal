"""生成几张 B站风格的封面（1280x720）。"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STICKERS = os.path.join(BASE, "skins", "closure", "stickers")
DOCS = os.path.join(BASE, "docs")

W, H = 1280, 720
ACCENT = (126, 222, 206)
YELLOW = (255, 214, 92)
RED = (255, 92, 108)
WHITE = (255, 255, 255)


def font(size, bold=True):
    for name in ("C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/msyh.ttc"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            continue
    return ImageFont.load_default()


def bg(color=(18, 21, 29)):
    img = Image.new("RGB", (W, H), color)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(16 + 14 * t), int(19 + 16 * t), int(27 + 20 * t)))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-200, -220, 700, 520], fill=(126, 222, 206, 46))
    gd.ellipse([820, 300, 1500, 940], fill=(255, 92, 108, 38))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    return Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")


def outline_text(draw, xy, text, f, fill, outline=(12, 14, 20), width=8):
    x, y = xy
    for dx in range(-width, width + 1, 2):
        for dy in range(-width, width + 1, 2):
            draw.text((x + dx, y + dy), text, font=f, fill=outline)
    draw.text((x, y), text, font=f, fill=fill)


def sticker(name, height):
    path = os.path.join(STICKERS, name)
    img = Image.open(path).convert("RGBA")
    ratio = height / img.height
    return img.resize((int(img.width * ratio), height), Image.LANCZOS)


def badge(img, text, xy, color=(255, 92, 108), size=34):
    draw = ImageDraw.Draw(img)
    f = font(size)
    x, y = xy
    tw = draw.textlength(text, font=f)
    draw.rounded_rectangle([x, y, x + tw + 44, y + size + 28], radius=(size + 28) // 2, fill=color)
    draw.text((x + 22, y + 12), text, font=f, fill=WHITE)


def cover_one():
    img = bg().convert("RGBA")
    s = sticker("sold_out_cut.png", 520)
    img.alpha_composite(s, (W - s.width - 40, H - s.height + 30))

    d = ImageDraw.Draw(img)
    outline_text(d, (60, 96), "桌面", font(112), YELLOW)
    outline_text(d, (60, 214), "我占了", font(112), WHITE)
    d.text((64, 350), "可露希尔 · Windows 桌宠", font=font(34), fill=ACCENT)
    badge(img, "免费 · 免安装", (64, 412), RED, 32)
    d.text((64, 500), "解压双击就能用", font=font(28), fill=(200, 212, 228))

    tag = font(30)
    t = "博士，桌面归我了"
    tw = d.textlength(t, font=tag)
    d.rounded_rectangle([64, 560, 64 + tw + 40, 620], radius=16, fill=(24, 27, 36))
    d.text((84, 572), t, font=tag, fill=WHITE)
    img.convert("RGB").save(os.path.join(DOCS, "cover_a.png"))


def cover_two():
    img = bg((22, 18, 26)).convert("RGBA")
    s = sticker("focus_card_cut.png", 430)
    img.alpha_composite(s, (W - s.width - 30, H - s.height - 20))

    d = ImageDraw.Draw(img)
    outline_text(d, (56, 110), "戳我", font(150), YELLOW)
    outline_text(d, (56, 280), "一次五毛", font(96), WHITE)
    d.text((60, 410), "桌宠 · 专注计时 · 公招计算器", font=font(30), fill=ACCENT)

    d.rounded_rectangle([60, 470, 470, 560], radius=18, fill=(24, 27, 36))
    d.text((84, 486), "包月有优惠，博士", font=font(34), fill=WHITE)
    badge(img, "点开看演示", (60, 600), RED, 30)
    img.convert("RGB").save(os.path.join(DOCS, "cover_b.png"))


def cover_three():
    img = bg((20, 20, 30)).convert("RGBA")
    d = ImageDraw.Draw(img)
    big = font(168)
    outline_text(d, (52, 70), "她", big, ACCENT)
    outline_text(d, (170, 70), "一直", big, WHITE)
    outline_text(d, (52, 240), "看着你", big, YELLOW)

    d.text((60, 470), "一个会占你屏幕角落的可露希尔", font=font(32), fill=(214, 224, 236))

    s = sticker("sold_out_cut.png", 300)
    img.alpha_composite(s, (W - s.width - 20, H - s.height - 10))
    badge(img, "Windows · 开源", (60, 540), RED, 30)
    img.convert("RGB").save(os.path.join(DOCS, "cover_c.png"))


def main():
    cover_one()
    cover_two()
    cover_three()
    print("covers done")


if __name__ == "__main__":
    main()
