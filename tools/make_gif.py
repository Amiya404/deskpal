"""拼一个 README 用的 GIF：先站着晃，再被戳一下。"""
import os

from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(BASE, "skins", "closure", "frames")
OUT = os.path.join(BASE, "docs", "preview.gif")

W, H = 320, 300
BG = (23, 26, 35)


def load(clip, count):
    folder = os.path.join(FRAMES, clip)
    files = sorted(f for f in os.listdir(folder) if f.endswith(".png"))[:count]
    out = []
    for name in files:
        img = Image.open(os.path.join(folder, name)).convert("RGBA")
        ratio = min(W / img.width, H / img.height)
        img = img.resize((max(1, int(img.width * ratio)), max(1, int(img.height * ratio))), Image.LANCZOS)
        out.append(img)
    return out


def main():
    idle = load("idle", 24)
    poke = load("interact_1", 24)
    frames = idle + poke

    rendered = []
    for img in frames:
        canvas = Image.new("RGB", (W, H), BG)
        x = (W - img.width) // 2
        y = H - img.height - 8
        canvas.paste(img, (x, y), img)
        rendered.append(canvas)

    rendered[0].save(
        OUT,
        save_all=True,
        append_images=rendered[1:],
        duration=66,
        loop=0,
        optimize=True,
    )
    print("gif ->", OUT, round(os.path.getsize(OUT) / 1024), "KB", len(rendered), "frames")


if __name__ == "__main__":
    main()
