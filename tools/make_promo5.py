"""宣传片 v5：加长、加动效（滑入/弹跳/涟漪/打字机/交叉淡化），公招改成大卡牌。"""
import math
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
WARM = (255, 199, 120)


def font(size, bold=False):
    name = "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc"
    try:
        return ImageFont.truetype(name, size)
    except Exception:
        return ImageFont.load_default()


F_HERO = font(92, True)
F_HEAD = font(36, True)
F_TAG = font(19)
F_NOTE = font(22)
F_CARD_T = font(26, True)
F_CARD_S = font(19)
F_NAME = font(21)
F_MINI = font(15)


def ease(t):
    return t * t * (3 - 2 * t)


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def desktop_bg():
    img = Image.new("RGB", (W, H), (24, 28, 38))
    draw = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        draw.line([(0, y), (W, y)], fill=(int(26 + 18 * t), int(30 + 22 * t), int(42 + 26 * t)))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-260, -200, 620, 520], fill=(90, 140, 210, 28))
    gd.ellipse([880, 260, 1500, 900], fill=(126, 222, 206, 22))
    glow = glow.filter(ImageFilter.GaussianBlur(110))
    base = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    bar = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bar)
    bd.rectangle([0, H - 46, W, H], fill=(18, 21, 29, 235))
    for i in range(5):
        x = 34 + i * 44
        bd.rounded_rectangle([x, H - 38, x + 28, H - 10], radius=6, fill=(52, 60, 76, 220))
    bd.rounded_rectangle([W - 190, H - 34, W - 20, H - 14], radius=8, fill=(40, 46, 58, 220))
    return Image.alpha_composite(base.convert("RGBA"), bar).convert("RGB")


def load_clip(clip, h=380):
    folder = os.path.join(FRAMES, clip)
    files = sorted(f for f in os.listdir(folder) if f.endswith(".png"))
    out = []
    for name in files:
        img = Image.open(os.path.join(folder, name)).convert("RGBA")
        ratio = h / img.height
        out.append(img.resize((int(img.width * ratio), h), Image.LANCZOS))
    return out


def shadow_card(size, radius=18, fill=(26, 30, 40), outline=(60, 68, 86)):
    w, h = size
    pad = 26
    canvas = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 6, pad + w, pad + h + 6], radius=radius, fill=(0, 0, 0, 110))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    canvas = Image.alpha_composite(canvas, sh)
    body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    bd.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=fill)
    bd.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, outline=outline, width=2)
    canvas.paste(body, (pad, pad), body)
    return canvas, pad


def recruit_card(w=560, h=430):
    """把公招结果画成一张大卡片。"""
    card, pad = shadow_card((w, h))
    d = ImageDraw.Draw(card)
    x0, y0 = pad + 26, pad + 22
    d.text((x0, y0), "公开招募", font=font(30, True), fill=TEXT)
    d.text((x0, y0 + 44), "勾选标签 · 实时出结果", font=F_MINI, fill=MUTED)

    tags = ["资深干员", "输出", "生存"]
    tx = x0
    for tag in tags:
        tw = d.textlength(tag, font=F_MINI) + 26
        d.rounded_rectangle([tx, y0 + 76, tx + tw, y0 + 110], radius=17, fill=ACCENT)
        d.text((tx + 13, y0 + 84), tag, font=F_MINI, fill=(18, 30, 28))
        tx += tw + 10

    d.text((x0, y0 + 132), "共 5 人 · 保底 ★★★★★", font=F_CARD_T, fill=ACCENT)
    names = ["因陀罗", "火神", "狮蝎", "绮良", "赤冬"]
    ny = y0 + 180
    for i, name in enumerate(names):
        d.rounded_rectangle([x0, ny, x0 + w - 52, ny + 38], radius=10, fill=(34, 39, 50))
        d.text((x0 + 16, ny + 8), name, font=F_NAME, fill=TEXT)
        d.text((x0 + w - 150, ny + 9), "★★★★★", font=F_MINI, fill=WARM)
        ny += 46
    d.text((x0, h - 34 + pad - pad), "", font=F_MINI, fill=MUTED)
    return card


def caption(img, tag, line, note, t=1.0, alpha=255):
    draw = ImageDraw.Draw(img)
    fade = int(255 * clamp(t * 1.4))
    a = min(alpha, fade)
    draw.rounded_rectangle([54, 44, 54 + draw.textlength(tag, font=F_TAG) + 26, 78], radius=10, fill=(20, 24, 32, a))
    draw.text((66, 51), tag, font=F_TAG, fill=ACCENT + (a,))
    draw.text((54, 92), line, font=F_HEAD, fill=TEXT + (a,))
    if note:
        shown = note[: max(0, int(len(note) * clamp((t - 0.25) / 0.6)))]
        max_w = W - 520
        if draw.textlength(shown, font=F_NOTE) <= max_w:
            draw.text((54, 140), shown, font=F_NOTE, fill=MUTED + (a,))
        else:
            cut = len(shown)
            while cut > 1 and draw.textlength(shown[:cut], font=F_NOTE) > max_w:
                cut -= 1
            draw.text((54, 138), shown[:cut], font=F_NOTE, fill=MUTED + (a,))
            rest = shown[cut:]
            if rest:
                draw.text((54, 166), rest, font=F_NOTE, fill=MUTED + (a,))
    return img


def bubble(img, text, x, y, scale=1.0):
    f = font(21, True)
    tmp = Image.new("RGBA", (10, 10))
    tw = ImageDraw.Draw(tmp).textlength(text, font=f)
    pad = 15
    w, h = int((tw + pad * 2) * scale), int((f.size + pad) * scale)
    layer = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([10, 10, 10 + w, 10 + h], radius=12, fill=(24, 27, 36, 250))
    d.polygon([(10 + 24, 10 + h), (10 + 42, 10 + h), (10 + 28, 10 + h + 11)], fill=(24, 27, 36, 250))
    d.text((10 + pad, 10 + 8), text, font=f, fill=(236, 244, 252, 255))
    img.alpha_composite(layer, (x, y))
    return img


def ripple(img, cx, cy, r, alpha):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for k, a in ((1.0, 200), (0.72, 120), (0.45, 70)):
        rr = int(r * k)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ACCENT + (int(a * alpha),), width=3)
    return Image.alpha_composite(img, layer)


# ---------------- 场景 ----------------
def rotate(img, deg):
    return img.rotate(deg, expand=True, resample=Image.BICUBIC)


def pet_of(clip, index, h):
    folder = os.path.join(FRAMES, clip)
    files = sorted(f for f in os.listdir(folder) if f.endswith(".png"))
    img = Image.open(os.path.join(folder, files[index % len(files)])).convert("RGBA")
    ratio = h / img.height
    return img.resize((int(img.width * ratio), h), Image.LANCZOS)


def scene_intro(pet, seconds=3.5):
    """片头：标题弹出，五只小人依次蹦出来。"""
    frames = []
    total = int(seconds * FPS)
    row = [
        ("idle", 4, 132, -4),
        ("interact_1", 8, 152, 3),
        ("idle", 12, 168, 0),
        ("interact_2", 6, 152, -3),
        ("happy", 4, 136, 4),
    ]
    pics = []
    for clip, idx, h, deg in row:
        art = rotate(pet_of(clip, idx, h), deg)
        pics.append(art)
    widths = [p.width for p in pics]
    gap = 26
    total_w = sum(widths) + gap * (len(pics) - 1)
    x0 = (W - total_w) // 2

    for i in range(total):
        t = i / (total - 1)
        bg = desktop_bg().convert("RGBA")
        dark = Image.new("RGBA", (W, H), (10, 12, 18, int(190 * (1 - t * 0.55))))
        bg = Image.alpha_composite(bg, dark)
        draw = ImageDraw.Draw(bg)

        zoom = 0.88 + 0.12 * ease(min(1, t * 2.6))
        f = font(int(F_HERO.size * zoom), True)
        title = "DeskPal"
        tw = draw.textlength(title, font=f)
        draw.text(((W - tw) / 2, 150 - 8 * (1 - t)), title, font=f, fill=TEXT)

        sub = "你的可露小助手"
        sw = draw.textlength(sub, font=F_HEAD)
        a2 = int(255 * clamp((t - 0.2) / 0.3))
        draw.text(((W - sw) / 2, 268), sub, font=F_HEAD, fill=ACCENT + (a2,))

        x = x0
        for k, art in enumerate(pics):
            appear = clamp((t - 0.28 - k * 0.07) / 0.22)
            if appear <= 0:
                x += widths[k] + gap
                continue
            pop = 0.55 + 0.45 * ease(appear)
            bob = math.sin((i / FPS) * 5 + k) * 6 * appear
            w = int(art.width * pop)
            h = int(art.height * pop)
            img = art.resize((max(1, w), max(1, h)), Image.LANCZOS)
            alpha = int(255 * appear)
            img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha / 255)))
            cx = x + (widths[k] - w) // 2
            cy = H - h - 26 + bob
            bg.alpha_composite(img, (cx, int(cy)))
            x += widths[k] + gap

        if t > 0.3:
            bg = confetti(bg, t, count=55)
        frames.append(bg.convert("RGB"))
    return frames


def scene_home(idle, seconds=4.0):
    frames = []
    total = int(seconds * FPS)
    bg0 = desktop_bg()
    for i in range(total):
        t = i / (total - 1)
        base = bg0.copy()
        pet = idle[i % len(idle)]
        px, py = W - pet.width - 60, H - 46 - pet.height
        base.paste(pet, (px, py), pet)
        base = base.convert("RGBA")
        base = caption(base, "01 · 待机", "不打卫戍也能看到的可露希尔姐姐", "不会卡你人，不会卡你盟约，不会让你满手对子", t=t)
        frames.append(base.convert("RGB"))
    return frames


def scene_poke(poke, seconds=4.0):
    frames = []
    total = int(seconds * FPS)
    bg0 = desktop_bg()
    pet = poke[0]
    px, py = W - pet.width - 60, H - 46 - pet.height
    cx, cy = px + pet.width // 2, py + pet.height // 2
    for i in range(total):
        t = i / (total - 1)
        base = bg0.copy().convert("RGBA")
        cur = poke[i % len(poke)]
        base.alpha_composite(cur, (px, py))
        if i < 22:
            ripple_t = i / 22
            base = ripple(base, cx, cy, 40 + 170 * ripple_t, 1 - ripple_t)
        if i > 8:
            pop = clamp((i - 8) / 10)
            scale = 0.6 + 0.4 * ease(pop)
            base = bubble(base, "摸摸头也是要收费的哦博士~", px - 120, py - 60, scale=scale)
        base = caption(base, "02 · 戳一下", "戳我？一次五毛", "移植了游戏中的动作，非常新鲜，非常可爱", t=t)
        frames.append(base.convert("RGB"))
    return frames


def scene_focus(idle, hud, saver, seconds=5.5):
    frames = []
    total = int(seconds * FPS)
    bg0 = desktop_bg()
    art = saver.resize((150, int(saver.height * 150 / saver.width)), Image.LANCZOS)
    x, y, vx, vy = 300, 180, 9, 7
    for i in range(total):
        t = i / (total - 1)
        base = bg0.copy().convert("RGBA")
        x += vx
        y += vy
        if x <= 30:
            x, vx = 30, abs(vx)
        if x + art.width >= W - 430:
            x, vx = W - 430 - art.width, -abs(vx)
        if y <= 70:
            y, vy = 70, abs(vy)
        if y + art.height >= H - 220:
            y, vy = H - 220 - art.height, -abs(vy)
        base.alpha_composite(art, (x, y))

        pet = idle[i % len(idle)]
        px, py = W - pet.width - 60, H - 46 - pet.height
        base.alpha_composite(pet, (px, py))

        if hud:
            hud_h = 84
            hud_w = int(hud.width * hud_h / hud.height)
            small = hud.resize((hud_w, hud_h), Image.LANCZOS)
            slide = clamp(i / 16)
            hy = int(py - hud_h + 6 - 40 * (1 - ease(slide)))
            base.alpha_composite(small, (px + (pet.width - hud_w) // 2, hy))
        base = caption(base, "03 · 专注", "可露姐姐手把手教学408", "还有见钱眼开玩偶，高兴吗？", t=t)
        frames.append(base.convert("RGB"))
    return frames


def scene_tools(seconds=6.0):
    frames = []
    total = int(seconds * FPS)
    bg0 = desktop_bg()
    card = recruit_card()
    panel = Image.open(os.path.join(DOCS, "panel_img.png")).convert("RGBA") if os.path.isfile(os.path.join(DOCS, "panel_img.png")) else None

    for i in range(total):
        t = i / (total - 1)
        base = bg0.copy().convert("RGBA")

        # 公招大卡：从中右滑入
        k1 = ease(clamp(i / 26))
        cw, ch = card.size
        cx = int(W - cw - 30 + 220 * (1 - k1))
        base.alpha_composite(card, (cx, int(H - 46 - ch + 20)))

        # 卡池面板
        if panel:
            k2 = ease(clamp((i - 10) / 26))
            ph = 190
            pw = int(panel.width * ph / panel.height)
            art = panel.resize((pw, ph), Image.LANCZOS)
            base.alpha_composite(art, (int(54 - 200 * (1 - k2)), 210))

        # 活动卡片
        k3 = ease(clamp((i - 18) / 26))
        ac = Image.new("RGBA", (300, 104), (0, 0, 0, 0))
        ad = ImageDraw.Draw(ac)
        ad.rounded_rectangle([0, 0, 299, 103], radius=14, fill=(26, 30, 40, 255), outline=(58, 66, 84, 255), width=2)
        ad.text((18, 14), "活动 · 星星不愿入睡", font=F_CARD_T, fill=TEXT)
        ad.text((18, 50), "还有 2 天 22 小时", font=F_CARD_S, fill=WARM)
        base.alpha_composite(ac, (int(54 - 200 * (1 - k3)), int(H - 46 - 120)))

        base = caption(base, "04 · 工具箱", "公招、卡池、活动小助手", "你懒得去看Wiki，对不对，对的", t=t)
        frames.append(base.convert("RGB"))
    return frames


def scene_outro(seconds=5.0):
    frames = []
    total = int(seconds * FPS)
    for i in range(total):
        t = i / (total - 1)
        bg = desktop_bg().convert("RGBA")
        dark = Image.new("RGBA", (W, H), (10, 12, 18, int(210 * min(1, t * 2.5))))
        bg = Image.alpha_composite(bg, dark)
        draw = ImageDraw.Draw(bg)

        url = "github.com/Amiya404/deskpal"
        f = font(50, True)
        tw = draw.textlength(url, font=f)
        a = int(255 * clamp(t * 3))
        draw.text(((W - tw) / 2, 196), url, font=f, fill=TEXT + (a,))

        line1 = "开源 · MIT License · DIY"
        f2 = font(24, True)
        w1 = draw.textlength(line1, font=f2)
        draw.text(((W - w1) / 2, 268), line1, font=f2, fill=ACCENT + (int(a * 0.95),))

        notes = [
            "同人作品，仅供娱乐，自己玩玩就好",
            "角色与美术素材版权归鹰角网络所有，请勿商用",
            "出问题自己负责，被凯尔希挂舰桥了概不负责（你俩可以一起，对吧）",
        ]
        f3 = font(19)
        ny = 336
        for idx, note in enumerate(notes):
            aa = int(255 * clamp((t - 0.25 - idx * 0.08) * 3))
            if aa <= 0:
                continue
            nw = draw.textlength(note, font=f3)
            draw.text(((W - nw) / 2, ny), note, font=f3, fill=MUTED + (aa,))
            ny += 32

        if t > 0.15:
            bg = confetti(bg, t, count=45)
        frames.append(bg.convert("RGB"))
    return frames


def confetti(img, t, count=60):
    import random
    rnd = random.Random(7)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(count):
        x = rnd.random() * W
        speed = 60 + rnd.random() * 140
        y = (rnd.random() * H + speed * t * 3) % (H + 80) - 40
        size = 4 + rnd.random() * 5
        color = rnd.choice([ACCENT, WARM, (255, 255, 255), (140, 200, 255)])
        drift = rnd.random() * 40 - 20
        d.rectangle([x + drift * t, y, x + drift * t + size, y + size], fill=color + (150,))
    return Image.alpha_composite(img, layer)


def scene_feed(poke, seconds=4.5):
    frames = []
    total = int(seconds * FPS)
    bg0 = desktop_bg()
    pet = poke[0]
    px, py = W - pet.width - 60, H - 46 - pet.height
    for i in range(total):
        t = i / (total - 1)
        base = bg0.copy().convert("RGBA")
        base.alpha_composite(poke[i % len(poke)], (px, py))
        if i > 6:
            pop = clamp((i - 6) / 9)
            base = bubble(base, "用你的钱哦博士，狠狠加糖", px - 170, py - 66, scale=0.6 + 0.4 * ease(pop))
        if i > 14:
            pop2 = clamp((i - 14) / 10)
            chip = Image.new("RGBA", (240, 76), (0, 0, 0, 0))
            cd = ImageDraw.Draw(chip)
            cd.rounded_rectangle([0, 0, 239, 75], radius=12, fill=(26, 30, 40, 250), outline=(58, 66, 84, 255), width=2)
            cd.text((16, 12), "请可露希尔喝咖啡", font=font(18, True), fill=TEXT)
            cd.text((16, 42), "心情 +6", font=font(17), fill=ACCENT)
            base.alpha_composite(chip, (int(px - 250 + 40 * (1 - pop2)), py + 20))
        base = caption(base, "03 · 投喂", "投喂咖啡（好像马上有联动）", "后面会做一个咖啡菜单，嗯，虽然你俩都喝不到", t=t)
        frames.append(base.convert("RGB"))
    return frames


def scene_achv(saver, seconds=4.5):
    frames = []
    total = int(seconds * FPS)
    bg0 = desktop_bg()
    titles = [("七日的坚守与陪伴", "连续打开 7 天"), ("我脸上有原石吗？", "单日被戳 100 次"), ("巴别塔的老工作狂", "累计专注 100 分钟")]
    for i in range(total):
        t = i / (total - 1)
        base = bg0.copy().convert("RGBA")
        card, pad = shadow_card((520, 300))
        d = ImageDraw.Draw(card)
        x0, y0 = pad + 24, pad + 20
        d.text((x0, y0), "成就册", font=font(28, True), fill=TEXT)
        d.text((x0, y0 + 40), "柔情可露，在线陪伴", font=F_MINI, fill=MUTED)
        yy = y0 + 78
        for idx, (name, hint) in enumerate(titles):
            appear = clamp((i - idx * 8) / 10)
            if appear <= 0:
                continue
            a = int(255 * appear)
            d.rounded_rectangle([x0, yy, x0 + 470, yy + 54], radius=10, fill=(34, 39, 50, a))
            d.text((x0 + 14, yy + 8), name, font=font(20, True), fill=TEXT + (a,))
            d.text((x0 + 14, yy + 30), hint, font=F_MINI, fill=MUTED + (a,))
            yy += 62
        base.alpha_composite(card, (W - card.width - 60, int(H - 46 - card.height - 10)))
        base = caption(base, "04 · 成就", "陪得越久，解锁越多", "好吧这个成就没啥用", t=t)
        frames.append(base.convert("RGB"))
    return frames


def crossfade(a, b, frames_count=6):
    out = []
    for k in range(1, frames_count + 1):
        t = k / (frames_count + 1)
        out.append(Image.blend(a, b, t))
    return out


def main():
    if os.path.isdir(TMP):
        shutil.rmtree(TMP)
    os.makedirs(TMP)

    idle = load_clip("idle", 380)
    poke = load_clip("interact_1", 380)
    hud = None
    hud_path = os.path.join(DOCS, "hud_shot4.png")
    if os.path.isfile(hud_path):
        try:
            import numpy as np
            arr = np.array(Image.open(hud_path).convert("RGBA"))
            mask = arr[:, :, :3].max(axis=2) < 14
            arr[:, :, 3][mask] = 0
            hud = Image.fromarray(arr, "RGBA").crop((0, 0, 575, 112))
        except Exception:
            hud = None
    saver = Image.open(os.path.join(STICKERS, "focus_card_cut.png")).convert("RGBA")

    clips = []
    clips.append(scene_intro(idle[0], 3.5))
    clips.append(scene_home(idle, 4.0))
    clips.append(scene_poke(poke, 4.5))
    clips.append(scene_focus(idle, hud, saver, 5.5))
    clips.append(scene_feed(poke, 4.5))
    clips.append(scene_tools(6.0))
    clips.append(scene_achv(saver, 4.5))
    clips.append(scene_outro(5.0))

    frames = []
    for idx, clip in enumerate(clips):
        if idx and frames:
            frames += crossfade(frames[-1], clip[0], 5)
        frames += clip

    for i, img in enumerate(frames):
        img.save(os.path.join(TMP, "f%05d.png" % i))
    print("frames", len(frames), "duration", round(len(frames) / FPS, 1))


if __name__ == "__main__":
    main()
