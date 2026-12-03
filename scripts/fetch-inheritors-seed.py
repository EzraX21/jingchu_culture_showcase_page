#!/usr/bin/env python3
"""从中国非物质文化遗产网抓取湖北省国家级代表性传承人，生成 inheritors.json。

运行：python scripts/fetch-inheritors-seed.py
依赖已有 backend/seed/heritage.json 做项目关联。
"""

from __future__ import annotations

import html
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://www.ihchina.cn/art/representative.html"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "backend" / "seed" / "inheritors.json"
HERITAGE = ROOT / "backend" / "seed" / "heritage.json"

CITY = {
    "420100": "武汉市", "420200": "黄石市", "420300": "十堰市", "420500": "宜昌市",
    "420600": "襄阳市", "420700": "鄂州市", "420800": "荆门市", "420900": "孝感市",
    "421000": "荆州市", "421100": "黄冈市", "421200": "咸宁市", "421300": "随州市",
    "422800": "恩施土家族苗族自治州", "429004": "仙桃市", "429005": "潜江市",
    "429006": "天门市", "429021": "神农架林区",
}


def clean(value: str) -> str:
    value = html.unescape(html.unescape(value or ""))
    value = re.sub(r"<br\s*/?>", " ", value, flags=re.I)
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def city_of(item: dict) -> str:
    code = str(item.get("city") or item.get("area") or "")
    if code in CITY:
        return CITY[code]
    prefix = code[:4] + "00" if len(code) >= 6 else ""
    if prefix in CITY:
        return CITY[prefix]
    province = clean(item.get("province", ""))
    for name in CITY:
        if name in province:
            return name
    return ""


def norm(value: str) -> str:
    return re.sub(r"[\s（）()·、，,。]", "", clean(value))


def batch_of(raw: str) -> str:
    text = clean(raw)
    match = re.search(r"((?:19|20)\d{2})年?[\(（]\s*(第[一二三四五六七八九十]+批)\s*[\)）]", text)
    if match:
        return f"{match.group(1)} · {match.group(2)}"
    match = re.search(r"(第[一二三四五六七八九十]+批)", text)
    return match.group(1) if match else text


def fetch_page(page: int) -> list[dict]:
    query = urllib.parse.urlencode({"province": "420000", "limit": "100", "p": str(page)})
    request = urllib.request.Request(
        f"{BASE}?{query}",
        headers={"User-Agent": "Mozilla/5.0 (compatible; JingchuHeritageSeed/1.0)"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return payload.get("list", [])


def main() -> None:
    heritage = json.loads(HERITAGE.read_text(encoding="utf-8"))["items"]
    by_name: dict[str, list[dict]] = {}
    by_code: dict[str, list[dict]] = {}
    for item in heritage:
        by_name.setdefault(norm(item["name"]), []).append(item)
        by_code.setdefault(item["code"], []).append(item)

    def match(item: dict) -> dict | None:
        name, code, city = norm(item.get("project", "")), clean(item.get("project_num", "")), city_of(item)
        candidates = by_name.get(name, [])
        if not candidates:
            for key, values in by_name.items():
                if name and (name in key or key in name):
                    candidates = values
                    break
        if candidates:
            return next((row for row in candidates if row.get("city") == city), candidates[0])
        candidates = by_code.get(code, [])
        if candidates:
            return next((row for row in candidates if row.get("city") == city), candidates[0] if len(candidates) == 1 else None)
        return None

    raw: dict[str, dict] = {}
    for page in (1, 2):
        for item in fetch_page(page):
            raw[str(item["id"])] = item

    records = []
    for item in raw.values():
        linked = match(item)
        bio = clean(item.get("content", ""))[:900]
        birth = clean(item.get("day", ""))
        if not birth:
            found = re.search(r"((?:19|20)\d{2})年(?:\s*(\d{1,2})\s*月)?生", bio)
            if found:
                birth = found.group(1) + (f".{int(found.group(2)):02d}" if found.group(2) else "")
        records.append({
            "slug": f"ccr-{item['id']}",
            "name": clean(item.get("title", "")),
            "sex": clean(item.get("sex", "")),
            "nation": clean(item.get("nation", "")),
            "birth": birth,
            "category": clean(item.get("type", "")),
            "project": clean(item.get("project", "")),
            "projectNum": clean(item.get("project_num", "")),
            "batch": batch_of(item.get("rx_time", "")),
            "region": re.sub(r"^湖北省", "", clean(item.get("province", ""))),
            "city": city_of(item),
            "bio": bio,
            "sourceName": "中国非物质文化遗产网",
            "sourceUrl": f"https://www.ihchina.cn/ccr_detail/{item['id']}.html",
            "verifiedAt": "2026-12-03",
            "heritageSlug": linked["slug"] if linked else None,
        })

    records.sort(key=lambda row: (row["category"], row["project"], row["name"]))
    OUT.write_text(
        json.dumps(
            {
                "version": "2026-12-03.2",
                "source": "中国非物质文化遗产网·国家级非物质文化遗产代表性项目代表性传承人（湖北省，141 人）",
                "items": records,
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    print(f"wrote {len(records)} records to {OUT}")


if __name__ == "__main__":
    main()
