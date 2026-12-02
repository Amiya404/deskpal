"""做一个流畅、少文字的展示 GIF：她在深色背景上连贯地切动作。"""
import os
import sys

from PIL import Image, ImageDraw

BASE = r"C:\Users\maxdu\Documents\deepseek-harness\default-workspace\deskpal"
sys.path.insert(0, os.path.join(BASE, "tools"))
import make_cover2 as m  # noqa: E402

FRAMES = os.path.join(BASE, "skins", "closure", "frames")
OUT = os.path.join(BASE, "docs", "showcase_v103.gif")
W, H = 440, 440


def load(clip, h=300):
    folder = os.path.join(FRAMES, clip)
    files = sorted(f for f in os.listdir(folder) if f.endswith(".png"))
    out = []
    for name in files:
        im = Image.open(os.path.join(folder, name)).convert("RGBA")
        ratio = h / im.height
        out.append(im.resize((int(im.width * ratio), h), Image.LANCZOS))
    return out


def main():
    idle = load("idle", 300)
    happy = load("happy", 300)
    cel = load("celebrate", 300)

    seq = idle + happy + cel + idle
    seq = seq[::2]

    bg = Image.new("RGB", (W, H), (22, 25, 33)).convert("RGBA")
    images = []
    for pet in seq:
        frame = bg.copy()
        px = (W - pet.width) // 2
        py = H - pet.height - 60
        frame.alpha_composite(pet, (px, py))
        # 极简：右下角一行小字
        d = ImageDraw.Draw(frame)
        t = "v1.0.3"
        tw = d.textlength(t, font=m.font(20))
        d.text((W - tw - 28, H - 44), t, font=m.font(20), fill=(150, 166, 186))
        images.append(frame.convert("RGB"))

    images[0].save(OUT, save_all=True, append_images=images[1:], duration=70, loop=0, optimize=True)
    print("gif", OUT, round(os.path.getsize(OUT) / 1024), "KB", "frames", len(images))


if __name__ == "__main__":
    main()
