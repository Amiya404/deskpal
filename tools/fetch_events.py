"""从 PRTS「活动一览」抓活动名、开始时间和状态。

用法：python tools/fetch_events.py
输出：data/events_prts.json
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
    "Accept-Language": "zh-CN,zh;q=0.9",
    "Referer": "https://prts.wiki/",
    "Accept-Encoding": "identity",
    "Connection": "close",
}

DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})\s+(\d{2}):(\d{2})")
CELL_RE = re.compile(r"<t[hd][^>]*>(.*?)</t[hd]>", re.S)


def to_epoch(match):
    y, mo, d, h, mi = (int(x) for x in match.groups())
    return calendar.timegm((y, mo, d, h, mi, 0, 0, 0, 0)) - 8 * 3600


def clean(cell):
    text = re.sub(r"<[^>]+>", " ", cell)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"\s+", " ", text).strip()


def main():
    url = "https://prts.wiki/w/" + urllib.parse.quote("活动一览")
    html = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8", "replace")

    events = []
    text = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    text = re.sub(r"\s+", " ", text)

    pattern = re.compile(
        r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\s+([^\s\d][^ ]{0,30}?)\s+(未开始|进行中|已结束|常驻|已关闭)"
    )
    seen = set()
    for match in pattern.finditer(text):
        stamp, name, status = match.group(1), match.group(2).strip(), match.group(3)
        if name in seen or len(name) > 30:
            continue
        seen.add(name)
        events.append({"name": name, "start": to_epoch(DATE_RE.search(stamp)), "status": status, "type": ""})

    events.sort(key=lambda e: e["start"])
    os.makedirs(DATA, exist_ok=True)
    with io.open(os.path.join(DATA, "events_prts.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(events, ensure_ascii=False, indent=1))
    print("PRTS 活动 %d 条 -> data/events_prts.json" % len(events))
    now = time.time()
    upcoming = [e for e in events if e["start"] > now]
    for item in upcoming[:3]:
        print("  待开始:", item["name"], time.strftime("%m-%d %H:%M", time.localtime(item["start"])), item["status"])
    started = [e for e in events if e["start"] <= now][-2:]
    for item in started:
        print("  已开始:", item["name"], time.strftime("%m-%d %H:%M", time.localtime(item["start"])), item["status"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
