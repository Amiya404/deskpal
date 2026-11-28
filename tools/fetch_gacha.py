"""从 PRTS「寻访一览」抓卡池名、起止时间和 UP 干员。

用法：python tools/fetch_gacha.py
输出：data/gacha_prts.json
"""
import calendar
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9",
    "Referer": "https://prts.wiki/",
    "Accept-Encoding": "identity",
    "Connection": "close",
}

TIME_RE = re.compile(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\s*[~～]\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2})")
TITLE_RE = re.compile(r'title="([^"]+)"')
CELL_RE = re.compile(r"<t[hd][^>]*>(.*?)</t[hd]>", re.S)


def to_epoch(text):
    return calendar.timegm(time.strptime(text, "%Y-%m-%d %H:%M")) - 8 * 3600


def names_in(cell):
    found = []
    for title in TITLE_RE.findall(cell):
        if "/" in title or title.startswith("文件:") or title in found:
            continue
        found.append(title)
    return found


def parse(html):
    banners = []
    for table in re.findall(r"<table.*?</table>", html, re.S):
        current = None
        for row in re.findall(r"<tr.*?</tr>", table, re.S):
            cells = CELL_RE.findall(row)
            if not cells:
                continue
            banner_titles = [t for t in TITLE_RE.findall(cells[0]) if "/" in t]
            if banner_titles:
                current = {
                    "name": banner_titles[0].rsplit("/", 1)[-1],
                    "start": 0,
                    "end": 0,
                    "up6": [],
                    "up5": [],
                }
                banners.append(current)
            if current is None:
                continue
            times = TIME_RE.search(re.sub(r"<[^>]+>", " ", " ".join(cells)))
            if times:
                current["start"] = to_epoch(times.group(1))
                current["end"] = to_epoch(times.group(2))
            for idx, cell in enumerate(cells):
                if 'id="charicon"' not in cell:
                    continue
                bucket = "up6" if idx == len(cells) - 2 else "up5"
                for name in names_in(cell):
                    if name not in current[bucket]:
                        current[bucket].append(name)
    return [b for b in banners if b["start"]]


def main():
    url = "https://prts.wiki/w/" + urllib.parse.quote("寻访一览")
    html = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8", "replace")
    banners = parse(html)
    banners.sort(key=lambda b: b["start"])
    os.makedirs(DATA, exist_ok=True)
    with io.open(os.path.join(DATA, "gacha_prts.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(banners, ensure_ascii=False, indent=1))
    print("PRTS 卡池 %d 条 -> data/gacha_prts.json" % len(banners))
    now = time.time()
    alive = [b for b in banners if b["start"] <= now < b["end"]]
    for item in alive:
        print(" 进行中:", item["name"], "UP6:", "、".join(item["up6"]))
    for item in banners[-2:]:
        print(" 最新:", item["name"], time.strftime("%m-%d %H:%M", time.localtime(item["start"])),
              "→", time.strftime("%m-%d %H:%M", time.localtime(item["end"])), item["up6"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
