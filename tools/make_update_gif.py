"""生成 v1.0.3 更新日志配图 GIF：庆祝动作 + 标题 + 咖啡店彩蛋。"""
import math
import os
import sys

BASE = r"C:\Users\maxdu\Documents\deepseek-harness\default-workspace\deskpal"
sys.path.insert(0, os.path.join(BASE, "tools"))
import make_cover2 as m  # noqa: E402  (bg/pet/sticker 复用)

W, H = 800, 450
FRAMES = os.path.join(BASE, "skins", "closure", "frames")
STICKERS = os.path.join(BASE, "skins", "closure", "stickers")
OUT = os.path.join(BASE, "docs", "update_v103.gif")
ACCENT = (126, 222, 206)
TEXT = (238, 244, 252)
MUTED = (146, 162, 182)
GOLD = (255, 199, 120)


def main():
    # 宠物：庆祝 + 开心混着
    cel = []
    for clip in ("celebrate", "happy"):
        folder = os.path.join(FRAMES, clip)
        files = sorted(f for f in os.listdir(folder) if f.endswith(".png"))
        for name in files:
            img = m.sticker if False else None
    # 直接用 make_cover2 的 pet() 逐帧
    from PIL import Image
    pet_frames = []
    for clip in ("celebrate", "happy"):
        folder = os.path.join(FRAMES, clip)
        files = sorted(f for f in os.listdir(folder) if f.endswith(".png"))
        for name in files:
            im = Image.open(os.path.join(folder, name)).convert("RGBA")
            ratio = 300 / im.height
            pet_frames.append(im.resize((int(im.width * ratio), 300), Image.LANCZOS))

    coin = m.sticker("sold_out_cut.png", 150) if os.path.isfile(os.path.join(STICKERS, "sold_out_cut.png")) else None

    images = []
    n = 40
    for i in range(n):
        base = m.bg().convert("RGBA").resize((W, H), Image.LANCZOS)
        from PIL import ImageDraw
        d = ImageDraw.Draw(base)
        f_big = m.font(54, True)
        d.text((48, 40), "v1.0.3", font=f_big, fill=TEXT)
        d.text((48, 116), "她学会挣钱了", font=m.font(28, True), fill=ACCENT)
        d.text((48, 164), "龙门币 · 咖啡店 · 成就面板", font=m.font(22), fill=MUTED)

        pet = pet_frames[i % len(pet_frames)]
        base.alpha_composite(pet, (W - pet.width - 40, H - pet.height))

        # 咖啡店彩蛋：右下角一块小字
        d.rounded_rectangle([48, 220, 320, 268], radius=12, fill=(26, 30, 40, 220))
        d.text((64, 230), "☕ 手冲咖啡 99 龙门币", font=m.font(19, True), fill=GOLD)

        images.append(base.convert("RGB"))

    images[0].save(OUT, save_all=True, append_images=images[1:], duration=90, loop=0, optimize=True)
    print("gif", OUT, round(os.path.getsize(OUT) / 1024), "KB")


if __name__ == "__main__":
    main()
