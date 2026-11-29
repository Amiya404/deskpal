import io

p = r"C:\Users\maxdu\Documents\deepseek-harness\default-workspace\deskpal\tools\make_cover2.py"
s = io.open(p, encoding="utf-8").read()

start = s.index("def cover():")
end = s.index("def strip_gif(")

new = '''def cover():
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


'''
s = s[:start] + new + s[end:]
io.open(p, "w", encoding="utf-8").write(s)
print("cover rewritten")
