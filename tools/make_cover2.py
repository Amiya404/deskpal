"""干净风格的封面 + 底排小人群 GIF（沿用宣传片的视觉语言）。"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(BASE, "skins", "closure", "frames")
STICKERS = os.path.join(BASE, "skins", "closure", "stickers")
DOCS = os.path.join(BASE, "docs")

W, H = 1280, 720
ACCENT = (126, 222, 206)
TEXT = (238, 244, 252)
MUTED = (146, 162, 182)


def font(size, bold=False):
    name = "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc"
    try:
        return ImageFont.truetype(name, size)
    except Exception:
        return ImageFont.load_default()


def bg():
    img = Image.new("RGB", (W, H), (24, 28, 38))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(26 + 18 * t), int(30 + 22 * t), int(42 + 26 * t)))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-260, -200, 620, 520], fill=(90, 140, 210, 30))
    gd.ellipse([880, 260, 1500, 900], fill=(126, 222, 206, 24))
    glow = glow.filter(ImageFilter.GaussianBlur(110))
    return Image.alpha_composite(img.convert("RGBA"), glow).convert("RGBA")


def pet(clip, index, h):
    folder = os.path.join(FRAMES, clip)
    files = sorted(f for f in os.listdir(folder) if f.endswith(".png"))
    img = Image.open(os.path.join(folder, files[index % len(files)])).convert("RGBA")
    ratio = h / img.height
    return img.resize((int(img.width * ratio), h), Image.LANCZOS)


def sticker(name, h):
    img = Image.open(os.path.join(STICKERS, name)).convert("RGBA")
    ratio = h / img.height
    return img.resize((int(img.width * ratio), h), Image.LANCZOS)


def rotate(img, deg):
    return img.rotate(deg, expand=True, resample=Image.BICUBIC)


def draw_floor(img, y, alpha=90):
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    d.ellipse([-200, y, W + 200, y + 120], fill=(0, 0, 0, alpha))
    overlay = overlay.filter(ImageFilter.GaussianBlur(40))
    return Image.alpha_composite(img, overlay)


def cover():
    img = bg()
    d = ImageDraw.Draw(img)

    d.rectangle([84, 112, 84 + 46, 118], fill=ACCENT)
    d.text((84, 130), "迷你小可露", font=font(22), fill=ACCENT)
    d.text((84, 164), "你的奸商桌宠", font=font(70, True), fill=TEXT)
    d.text((84, 262), "不打卫也能看到可爱的可露希尔姐姐", font=font(26), fill=MUTED)

    pill = "放心，不要你钱，也不偷看你微信钱包"
    f_pill = font(20)
    pw = d.textlength(pill, font=f_pill) + 40
    d.rounded_rectangle([84, 312, 84 + pw, 352], radius=20, fill=(28, 33, 43))
    d.text((104, 320), pill, font=f_pill, fill=ACCENT)

    img = draw_floor(img, H - 210)

    row = [
        ("idle", 6, 132, -4),
        ("interact_1", 10, 152, 3),
        ("idle", 14, 168, 0),
        ("interact_2", 8, 152, -3),
        ("happy", 6, 136, 4),
    ]
    total = sum(pet(c, i, h).width for c, i, h, d2 in row) + 26 * (len(row) - 1)
    x = max(60, (W - total) // 2)
    for clip, idx, h, deg in row:
        art = rotate(pet(clip, idx, h), deg)
        img.alpha_composite(art, (x, H - art.height - 26))
        x += art.width + 26

    s_img = rotate(sticker("sold_out_cut.png", 210), 6)
    img.alpha_composite(s_img, (W - s_img.width - 56, 44))
    img.convert("RGB").save(os.path.join(DOCS, "cover_clean.png"))
    print("cover_clean.png")


def strip_gif(frames=40):
    """底排小人群，轻轻上下浮动。"""
    images = []
    row = [
        ("idle", 4, 150),
        ("interact_1", 8, 172),
        ("idle", 12, 190),
        ("interact_2", 6, 172),
        ("happy", 4, 154),
    ]
    widths = [pet(c, i, h).width for c, i, h in row]
    total = sum(widths) + 26 * (len(row) - 1)
    x0 = (W - total) // 2

    for f in range(frames):
        canvas = bg().convert("RGBA")
        x = x0
        for i, (clip, idx, h) in enumerate(row):
            bob = math.sin((f / frames) * 2 * math.pi + i * 0.9) * 9
            art = pet(clip, idx + (f // 2), h)
            canvas.alpha_composite(art, (x, int(H - art.height - 60 + bob)))
            x += widths[i] + 26
        images.append(canvas.convert("RGB").crop((0, 250, W, H)).resize((800, 294), Image.LANCZOS))

    out = os.path.join(DOCS, "pets_strip.gif")
    images[0].save(out, save_all=True, append_images=images[1:], duration=66, loop=0, optimize=True)
    print("pets_strip.gif", round(os.path.getsize(out) / 1024), "KB")


def main():
    cover()
    strip_gif()


if __name__ == "__main__":
    main()
