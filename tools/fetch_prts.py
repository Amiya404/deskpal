"""从 PRTS wiki 的 Cargo 接口抓公开招募池（和它自己的公招计算器同源）。

用法：python tools/fetch_prts.py
输出：data/operators.json
"""
import json
import os
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9",
    "Referer": "https://prts.wiki/w/%E5%85%AC%E6%8B%9B%E8%AE%A1%E7%AE%97",
}

PARAMS = {
    "action": "cargoquery",
    "format": "json",
    "tables": "chara,char_obtain",
    "limit": "5000",
    "fields": "chara.profession,chara.position,chara.rarity,chara.tag,chara.cn,chara.charId,char_obtain.obtainMethod",
    "where": 'char_obtain.obtainMethod like "%公开招募%" AND chara.charIndex>0',
    "join_on": "chara._pageName=char_obtain._pageName",
}

SENIOR = "资深干员"
TOP = "高级资深干员"


def main():
    url = "https://prts.wiki/api.php?" + urllib.parse.urlencode(PARAMS)
    raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
    data = json.loads(raw.decode("utf-8"))
    rows = data.get("cargoquery") or []
    if not rows:
        print("接口没返回数据:", str(data)[:200])
        return 1

    operators = []
    for item in rows:
        row = item.get("title") or {}
        name = row.get("cn") or ""
        if not name:
            continue
        rarity = int(row.get("rarity") or 0) + 1
        tags = [row.get("profession") or "", row.get("position") or ""]
        tags += [t for t in (row.get("tag") or "").split(" ") if t]
        tags = [t for t in tags if t]
        if rarity >= 5:
            tags.append(SENIOR)
        if rarity >= 6:
            tags.append(TOP)
        operators.append(
            {
                "id": row.get("charId") or "",
                "name": name,
                "rarity": rarity,
                "profession": row.get("profession") or "",
                "position": row.get("position") or "",
                "tags": tags,
                "obtain": row.get("obtainMethod") or "",
            }
        )

    operators.sort(key=lambda o: (-o["rarity"], o["name"]))
    os.makedirs(DATA, exist_ok=True)
    out = os.path.join(DATA, "operators.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(operators, fh, ensure_ascii=False, separators=(",", ":"))
    print("PRTS 招募池 %d 人 -> data/operators.json" % len(operators))
    return 0


if __name__ == "__main__":
    sys.exit(main())
