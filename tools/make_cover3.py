"""在干净风格上套「桌面我占了」的标题。"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_cover2 as base  # noqa: E402

W, H = base.W, base.H
ACCENT, TEXT, MUTED = base.ACCENT, base.TEXT, base.MUTED
DOCS = base.DOCS


def main():
    img = base.bg()
    d = ImageDraw.Draw(img)

    d.rectangle([84, 112, 84 + 46, 118], fill=ACCENT)
    d.text((84, 130), "桌宠 · Windows", font=base.font(22), fill=ACCENT)
    d.text((84, 166), "桌面我占了", font=base.font(72, True), fill=TEXT)
    d.text((84, 262), "可露希尔站这儿了，还顺便帮你计时", font=base.font(26), fill=MUTED)

    d.rounded_rectangle([84, 318, 84 + 176, 358], radius=20, fill=(28, 33, 43))
    d.text((100, 326), "免费 · 免安装", font=base.font(19), fill=ACCENT)
    d.rounded_rectangle([278, 318, 278 + 168, 358], radius=20, fill=(28, 33, 43))
    d.text((294, 326), "解压就能跑", font=base.font(19), fill=MUTED)

    img = base.draw_floor(img, H - 210)

    row = [
        ("idle", 6, 132, -4),
        ("interact_1", 10, 152, 3),
        ("idle", 14, 168, 0),
        ("interact_2", 8, 152, -3),
        ("happy", 6, 136, 4),
    ]
    widths = [base.pet(c, i, h).width for c, i, h, deg in row]
    total = sum(widths) + 26 * (len(row) - 1)
    x = (W - total) // 2
    for (clip, idx, h, deg), w in zip(row, widths):
        art = base.rotate(base.pet(clip, idx, h), deg)
        img.alpha_composite(art, (x, H - art.height - 26))
        x += w + 26

    s = base.rotate(base.sticker("sold_out_cut.png", 210), 6)
    img.alpha_composite(s, (W - s.width - 56, 44))

    out = os.path.join(DOCS, "cover_final.png")
    img.convert("RGB").save(out)
    print("cover_final.png", img.size)


if __name__ == "__main__":
    main()
