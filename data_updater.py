"""卡池 / 活动数据的热更新：直接抓 PRTS 页面，失败就静默保留旧数据。"""
from __future__ import annotations

import calendar
import json
import os
import re
import time
import urllib.parse
import urllib.request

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
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})\s+(\d{2}):(\d{2})")
CELL_RE = re.compile(r"<t[hd][^>]*>(.*?)</t[hd]>", re.S)
TITLE_RE = re.compile(r'title="([^"]+)"')


def _fetch(page: str) -> str:
    url = "https://prts.wiki/w/" + urllib.parse.quote(page)
    data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45).read()
    return data.decode("utf-8", "replace")


def _epoch(match) -> int:
    y, mo, d, h, mi = (int(x) for x in match.groups())
    return calendar.timegm((y, mo, d, h, mi, 0, 0, 0, 0)) - 8 * 3600


def parse_gacha(html: str):
    banners = []
    for table in re.findall(r"<table.*?</table>", html, re.S):
        current = None
        for row in re.findall(r"<tr.*?</tr>", table, re.S):
            cells = CELL_RE.findall(row)
            if not cells:
                continue
            titles = [t for t in TITLE_RE.findall(cells[0]) if "/" in t]
            if titles:
                current = {
                    "name": titles[0].rsplit("/", 1)[-1],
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
                current["start"] = calendar.timegm(time.strptime(times.group(1), "%Y-%m-%d %H:%M")) - 8 * 3600
                current["end"] = calendar.timegm(time.strptime(times.group(2), "%Y-%m-%d %H:%M")) - 8 * 3600
            for idx, cell in enumerate(cells):
                if 'id="charicon"' not in cell:
                    continue
                bucket = "up6" if idx == len(cells) - 2 else "up5"
                for name in TITLE_RE.findall(cell):
                    if "/" in name or name.startswith("文件:"):
                        continue
                    if name not in current[bucket]:
                        current[bucket].append(name)
    return [b for b in banners if b["start"]]


def parse_events(html: str):
    text = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    text = re.sub(r"\s+", " ", text)
    pattern = re.compile(
        r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\s+([^\s\d][^ ]{0,30}?)\s+(未开始|进行中|已结束|常驻|已关闭)"
    )
    events, seen = [], set()
    for match in pattern.finditer(text):
        stamp, name, status = match.group(1), match.group(2).strip(), match.group(3)
        if name in seen or len(name) > 30:
            continue
        seen.add(name)
        events.append(
            {"name": name, "start": _epoch(DATE_RE.search(stamp)), "status": status, "type": ""}
        )
    return events


def _write(path: str, payload):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def update_all(data_dir: str) -> dict:
    """返回 {'gacha': 条数, 'events': 条数, 'ok': bool}"""
    result = {"gacha": 0, "events": 0, "ok": False}
    try:
        html = _fetch("寻访一览")
        banners = parse_gacha(html)
        if banners:
            path = os.path.join(data_dir, "gacha_prts.json")
            merged = {}
            if os.path.isfile(path):
                try:
                    with open(path, "r", encoding="utf-8") as fh:
                        for item in json.load(fh):
                            merged[item.get("name")] = item
                except Exception:
                    merged = {}
            for item in banners:
                merged[item.get("name")] = item
            out = sorted(merged.values(), key=lambda b: b.get("start", 0))
            _write(path, out)
            result["gacha"] = len(out)
    except Exception:
        pass
    try:
        html = _fetch("活动一览")
        events = parse_events(html)
        if events:
            path = os.path.join(data_dir, "events_prts.json")
            merged = {}
            if os.path.isfile(path):
                try:
                    with open(path, "r", encoding="utf-8") as fh:
                        for item in json.load(fh):
                            merged[item.get("name")] = item
                except Exception:
                    merged = {}
            for item in events:
                merged[item.get("name")] = item
            out = sorted(merged.values(), key=lambda e: e.get("start", 0))
            _write(path, out)
            result["events"] = len(out)
    except Exception:
        pass
    result["ok"] = bool(result["gacha"] or result["events"])
    return result
