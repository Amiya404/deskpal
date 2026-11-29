"""宣传片 v3：把桌宠放进"桌面"场景里演，加上屏保弹跳动画。"""
import os
import shutil

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(BASE, "skins", "closure", "frames")
STICKERS = os.path.join(BASE, "skins", "closure", "stickers")
DOCS = os.path.join(BASE, "docs")
TMP = os.path.join(BASE, "tools", "_promo_frames")

W, H, FPS = 1280, 720, 30
ACCENT = (126, 222, 206)
TEXT = (238, 244, 252)
MUTED = (146, 162, 182)


def font(size, bold=False):
    name = "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc"
    try:
        return ImageFont.truetype(name, size)
    except Exception:
        return ImageFont.load_default()


F_HEAD = font(34, True)
F_TAG = font(19)
F_NOTE = font(21)


def desktop_bg():
    """假装是一张干净的桌面：渐变壁纸 + 底部任务栏。"""
    img = Image.new("RGB", (W, H), (24, 28, 38))
    draw = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        draw.line([(0, y), (W, y)], fill=(int(26 + 18 * t), int(30 + 22 * t), int(42 + 26 * t)))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-260, -200, 620, 520], fill=(90, 140, 210, 26))
    gd.ellipse([880, 260, 1500, 900], fill=(126, 222, 206, 20))
    glow = glow.filter(ImageFilter.GaussianBlur(110))
    base = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")

    # 任务栏
    bar = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bar)
    bd.rectangle([0, H - 46, W, H], fill=(18, 21, 29, 235))
    for i in range(5):
        x = 34 + i * 44
        bd.rounded_rectangle([x, H - 38, x + 28, H - 10], radius=6, fill=(52, 60, 76, 220))
    bd.rounded_rectangle([W - 190, H - 34, W - 20, H - 14], radius=8, fill=(40, 46, 58, 220))
    base = Image.alpha_composite(base.convert("RGBA"), bar).convert("RGB")
    return base


def load_clip(clip, h=380):
    folder = os.path.join(FRAMES, clip)
    files = sorted(f for f in os.listdir(folder) if f.endswith(".png"))
    out = []
    for name in files:
        img = Image.open(os.path.join(folder, name)).convert("RGBA")
        ratio = h / img.height
        out.append(img.resize((int(img.width * ratio), h), Image.LANCZOS))
    return out


def overlay_caption(img, tag, line, note):
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([54, 44, 54 + draw.textlength(tag, font=F_TAG) + 26, 44 + 34], radius=10, fill=(20, 24, 32))
    draw.text((66, 51), tag, font=F_TAG, fill=ACCENT)
    draw.text((54, 92), line, font=F_HEAD, fill=TEXT)
    if note:
        draw.text((54, 138), note, font=F_NOTE, fill=MUTED)
    return img


def bubble_text(img, text, x, y, small=False):
    f = font(22, True) if not small else font(18)
    draw = ImageDraw.Draw(img)
    pad = 16
    tw = draw.textlength(text, font=f)
    box_w = tw + pad * 2
    box_h = (f.size + pad)
    draw.rounded_rectangle([x, y, x + box_w, y + box_h], radius=12, fill=(24, 27, 36))
    draw.polygon([(x + 26, y + box_h), (x + 44, y + box_h), (x + 30, y + box_h + 12)], fill=(24, 27, 36))
    draw.text((x + pad, y + 9), text, font=f, fill=(236, 244, 252))
    return img


def scene_home(clip, seconds, tag, line, note, bubble=None):
    frames = []
    total = int(seconds * FPS)
    bg = desktop_bg()
    for i in range(total):
        base = bg.copy()
        pet = clip[i % len(clip)]
        px = W - pet.width - 60
        py = H - 46 - pet.height
        base.paste(pet, (px, py), pet)
        base = overlay_caption(base, tag, line, note)
        if bubble:
            base = bubble_text(base, bubble, px - 40, py - 60)
        frames.append(base)
    return frames


def scene_hud(pic, seconds, tag, line, note):
    frames = []
    total = int(seconds * FPS)
    bg = desktop_bg()
    for i in range(total):
        t = i / max(1, total - 1)
        base = bg.copy()
        z = 1.0 + 0.05 * t
        art = pic.resize((int(pic.width * z), int(pic.height * z)), Image.LANCZOS)
        base.paste(art, (W - art.width - 40, H - 46 - art.height + 20), art)
        base = overlay_caption(base, tag, line, note)
        frames.append(base)
    return frames


def scene_bounce(pic, seconds, tag, line, note):
    """屏保小人：在屏幕里弹来弹去。"""
    frames = []
    total = int(seconds * FPS)
    bg = desktop_bg()
    art = pic.resize((190, int(pic.height * 190 / pic.width)), Image.LANCZOS)
    x, y = 240, 200
    vx, vy = 7, 5
    for i in range(total):
        base = bg.copy()
        x += vx
        y += vy
        if x <= 20:
            x, vx = 20, abs(vx)
        if x + art.width >= W - 20:
            x, vx = W - 20 - art.width, -abs(vx)
        if y <= 60:
            y, vy = 60, abs(vy)
        if y + art.height >= H - 56:
            y, vy = H - 56 - art.height, -abs(vy)
        base.paste(art, (x, y), art)
        base = overlay_caption(base, tag, line, note)
        frames.append(base)
    return frames


def scene_pic(pic, seconds, tag, line, note, zoom=True):
    frames = []
    total = int(seconds * FPS)
    bg = desktop_bg()
    for i in range(total):
        t = i / max(1, total - 1)
        base = bg.copy()
        z = 1.0 + (0.06 * t if zoom else 0.0)
        art = pic.resize((int(pic.width * z), int(pic.height * z)), Image.LANCZOS)
        base.paste(art, ((W - art.width) // 2, H - 46 - art.height - 20), art)
        base = overlay_caption(base, tag, line, note)
        frames.append(base)
    return frames


def scene_card(path, seconds):
    art = Image.open(path).convert("RGB").resize((W, H), Image.LANCZOS)
    return [art.copy() for _ in range(int(seconds * FPS))]


def punch_black(img):
    try:
        import numpy as np
        arr = np.array(img.convert("RGBA"))
        mask = arr[:, :, :3].max(axis=2) < 14
        arr[:, :, 3][mask] = 0
        return Image.fromarray(arr, "RGBA")
    except Exception:
        return img


def main():
    if os.path.isdir(TMP):
        shutil.rmtree(TMP)
    os.makedirs(TMP)

    idle = load_clip("idle", 380)
    poke = load_clip("interact_1", 380)
    hud = punch_black(Image.open(os.path.join(DOCS, "hud_shot4.png"))) if os.path.isfile(os.path.join(DOCS, "hud_shot4.png")) else None
    recruit = punch_black(Image.open(os.path.join(DOCS, "recruit_ui.png"))) if os.path.isfile(os.path.join(DOCS, "recruit_ui.png")) else None
    panel = Image.open(os.path.join(DOCS, "panel_img.png")).convert("RGBA") if os.path.isfile(os.path.join(DOCS, "panel_img.png")) else None
    saver = Image.open(os.path.join(STICKERS, "focus_card_cut.png")).convert("RGBA")

    frames = []
    frames += scene_card(os.path.join(DOCS, "card_intro.png"), 2.0)
    frames += scene_home(idle, 3.5, "01 · 它就站在那", "占个角落，不吵你", "透明置顶，空白处照样点得到后面的窗口")
    frames += scene_home(poke, 3.5, "02 · 戳一下", "戳我？一次五毛", "换动作、冒台词，台词是游戏原句", bubble="摸摸头也是要收费的哦博士~")
    if hud:
        frames += scene_hud(hud, 4.0, "03 · 专注", "二十五分钟，我盯着表", "头顶有进度条，最后一分钟会闪")
    frames += scene_bounce(saver, 4.5, "04 · 专注时", "我还会满屏幕弹", "老式屏保那种，碰边就反弹")
    if recruit:
        frames += scene_pic(recruit, 4.0, "05 · 公招", "想赌一把？标签勾好", "保底几星、可能出谁，勾完立刻出结果")
    if panel:
        frames += scene_pic(panel, 3.5, "06 · 卡池", "什么时候过期，我提醒你", "别到时候拍大腿")
    frames += scene_card(os.path.join(DOCS, "card_outro.png"), 2.5)

    for i, img in enumerate(frames):
        img.save(os.path.join(TMP, "f%05d.png" % i))
    print("frames", len(frames), "duration", round(len(frames) / FPS, 1))


if __name__ == "__main__":
    main()
