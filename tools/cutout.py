import os
import sys
from collections import deque

from PIL import Image, ImageDraw, ImageFilter

BASE = r"C:\Users\maxdu\Documents\deepseek-harness\default-workspace\deskpal"
src = sys.argv[1]
dst = sys.argv[2]

image = Image.open(os.path.join(BASE, "skins", "closure", "stickers", src)).convert("RGBA")
rgb = image.convert("RGB")
w, h = rgb.size

MAGIC = (255, 0, 255)
for seed in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
    ImageDraw.floodfill(rgb, seed, MAGIC, thresh=70)

px = rgb.load()
alpha = Image.new("L", (w, h), 255)
ap = alpha.load()
for y in range(h):
    for x in range(w):
        r, g, b = px[x, y]
        if abs(r - MAGIC[0]) < 8 and g < 8 and abs(b - MAGIC[2]) < 8:
            ap[x, y] = 0

alpha = alpha.filter(ImageFilter.GaussianBlur(0.8))
alpha = alpha.point(lambda v: 0 if v < 70 else 255)

# 去掉零碎小白点
solid = bytearray(w * h)
ap = alpha.load()
for y in range(h):
    for x in range(w):
        solid[y * w + x] = 1 if ap[x, y] else 0
seen = bytearray(w * h)
for idx in range(w * h):
    if not solid[idx] or seen[idx]:
        continue
    queue = deque([idx])
    seen[idx] = 1
    comp = []
    while queue:
        cur = queue.popleft()
        comp.append(cur)
        y, x = divmod(cur, w)
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                n = ny * w + nx
                if solid[n] and not seen[n]:
                    seen[n] = 1
                    queue.append(n)
    if len(comp) < 80:
        for cur in comp:
            y, x = divmod(cur, w)
            ap[x, y] = 0

image.putalpha(alpha)
bbox = image.getbbox()
if bbox:
    image = image.crop(bbox)
image.save(os.path.join(BASE, "skins", "closure", "stickers", dst))
print("saved", dst, image.size)
