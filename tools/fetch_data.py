"""从 ArknightsGameData 拉取游戏数据，裁成桌宠用的小 JSON。

优先走 jsDelivr（可直连），失败再试 GitHub raw 的固定 IP。
用法：python tools/fetch_data.py
输出：data/operators.json、data/banners.json
"""
import json
import os
import socket
import ssl
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

CDN = "https://cdn.jsdelivr.net/gh/Kengxxiao/ArknightsGameData@master/zh_CN/gamedata/excel/%s"
RAW_HOST = "raw.githubusercontent.com"
RAW_IPS = ["185.199.108.133", "185.199.109.133", "185.199.110.133", "185.199.111.133"]
RAW_PATH = "/Kengxxiao/ArknightsGameData/master/zh_CN/gamedata/excel/%s"


def _fetch_raw(ip: str, path: str) -> bytes:
    ctx = ssl.create_default_context()
    sock = socket.create_connection((ip, 443), timeout=30)
    tls = ctx.wrap_socket(sock, server_hostname=RAW_HOST)
    tls.sendall(
        (
            "GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: DeskPal\r\n"
            "Accept-Encoding: identity\r\nConnection: close\r\n\r\n"
            % (RAW_PATH % path, RAW_HOST)
        ).encode()
    )
    data = b""
    while True:
        piece = tls.recv(65536)
        if not piece:
            break
        data += piece
    tls.close()
    head, _, body = data.partition(b"\r\n\r\n")
    if b"200 OK" not in head.split(b"\r\n")[0]:
        raise RuntimeError(head.split(b"\r\n")[0])
    return body


def fetch(name: str) -> bytes:
    try:
        with urllib.request.urlopen(CDN % name, timeout=60) as resp:
            return resp.read()
    except Exception as exc:
        print("  jsDelivr 失败（%s），改走固定 IP" % exc)
    last = None
    for ip in RAW_IPS:
        try:
            return _fetch_raw(ip, name)
        except Exception as exc:
            last = exc
    raise RuntimeError("全部源都失败：%s" % last)


def main():
    os.makedirs(DATA, exist_ok=True)

    print("拉 character_table.json（约 16MB，稍等）...")
    chars = json.loads(fetch("character_table.json"))
    operators = []
    for key, item in chars.items():
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        tags = item.get("tagList") or []
        rarity = item.get("rarity")
        if not name or not tags or rarity is None:
            continue
        if item.get("isNotObtainable") or item.get("profession") == "TOKEN":
            continue
        # 只有公开招募池里的干员才算数
        if "招募寻访" not in (item.get("itemObtainApproach") or ""):
            continue
        if isinstance(rarity, str) and rarity.startswith("TIER_"):
            rarity = int(rarity.split("_")[1])
        else:
            rarity = int(rarity) + 1
        operators.append(
            {
                "id": key,
                "name": name,
                "rarity": rarity,
                "tags": tags,
                "profession": item.get("profession"),
            }
        )
    operators.sort(key=lambda x: (-x["rarity"], x["name"]))
    ops_path = os.path.join(DATA, "operators.json")
    if os.path.exists(ops_path):
        print("干员池已存在（PRTS 版），跳过，不覆盖")
        operators = []
    with open(ops_path, "w" if operators else os.devnull, encoding="utf-8") as fh:
        json.dump(operators, fh, ensure_ascii=False, separators=(",", ":"))
    print("干员 %d 条 -> data/operators.json" % len(operators))

    print("拉 gacha_table.json ...")
    gacha = json.loads(fetch("gacha_table.json"))
    banners = []
    for pool in gacha.get("gachaPoolClient", []):
        name = pool.get("gachaPoolName") or ""
        open_time = pool.get("openTime")
        if not name or not open_time:
            continue
        banners.append(
            {
                "id": pool.get("gachaPoolId"),
                "name": name,
                "open": int(open_time),
                "end": int(pool.get("endTime") or 0),
                "type": pool.get("gachaRuleType") or "",
                "summary": pool.get("gachaPoolSummary") or "",
            }
        )
    banners.sort(key=lambda x: x["open"])
    with open(os.path.join(DATA, "banners.json"), "w", encoding="utf-8") as fh:
        json.dump(banners, fh, ensure_ascii=False, separators=(",", ":"))
    print("卡池 %d 条 -> data/banners.json" % len(banners))


if __name__ == "__main__":
    sys.exit(main())
