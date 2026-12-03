#!/usr/bin/env python3
"""从中国非物质文化遗产网抓取湖北省国家级名录，生成 backend/seed/heritage.json。

只保留简介摘录与官方链接，不下载图片、不复制全文。
运行：python scripts/fetch-heritage-seed.py
"""

from __future__ import annotations

import html
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://www.ihchina.cn/getProject.html"
OUT = Path(__file__).resolve().parent.parent / "backend" / "seed" / "heritage.json"

CITY = {
    "420100": "武汉市", "420200": "黄石市", "420300": "十堰市", "420500": "宜昌市",
    "420600": "襄阳市", "420700": "鄂州市", "420800": "荆门市", "420900": "孝感市",
    "421000": "荆州市", "421100": "黄冈市", "421200": "咸宁市", "421300": "随州市",
    "422800": "恩施土家族苗族自治州", "429004": "仙桃市", "429005": "潜江市",
    "429006": "天门市", "429021": "神农架林区",
}
CENTER = {
    "武汉市": (30.5928, 114.3055), "黄石市": (30.1997, 115.0389), "十堰市": (32.6292, 110.7980),
    "宜昌市": (30.6919, 111.2865), "襄阳市": (32.0090, 112.1224), "鄂州市": (30.3919, 114.8949),
    "荆门市": (31.0354, 112.1993), "孝感市": (30.9246, 113.9169), "荆州市": (30.3350, 112.2397),
    "黄冈市": (30.4537, 114.8724), "咸宁市": (29.8413, 114.3225), "随州市": (31.6902, 113.3826),
    "恩施土家族苗族自治州": (30.2720, 109.4880), "仙桃市": (30.3626, 113.4544),
    "潜江市": (30.4016, 112.8993), "天门市": (30.6634, 113.1661), "神农架林区": (31.7446, 110.6759),
}
ACCENT = {
    "民间文学": "#d7bb7b", "传统音乐": "#78dfc2", "传统舞蹈": "#e99a78", "传统戏剧": "#c9a6e8",
    "曲艺": "#8fc7b4", "传统体育、游艺与杂技": "#efce86", "传统美术": "#f0a6a0",
    "传统技艺": "#75dec6", "传统医药": "#a8d08d", "民俗": "#d9be7c",
}


def clean(value: str) -> str:
    value = html.unescape(html.unescape(value or ""))
    value = re.sub(r"<br\s*/?>", " ", value, flags=re.I)
    value = re.sub(r"<[^>]+>", " ", value)
    value = value.replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", value).strip()


def batch_of(raw: str) -> str:
    text = clean(raw)
    match = re.search(r"((?:19|20)\d{2})\s*[\(（]\s*(第[一二三四五六七八九十]+批)\s*[\)）]", text)
    return f"{match.group(1)} · {match.group(2)}" if match else text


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
    return "湖北省"


def fetch_page(page: int) -> list[dict]:
    query = urllib.parse.urlencode({
        "province": "420000", "category_id": "16", "limit": "100", "p": str(page),
    })
    request = urllib.request.Request(
        f"{BASE}?{query}",
        headers={"User-Agent": "Mozilla/5.0 (compatible; JingchuHeritageSeed/1.0)"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return payload.get("list", [])


def main() -> None:
    raw: dict[str, dict] = {}
    for page in (1, 2):
        for item in fetch_page(page):
            raw[str(item["id"])] = item

    records = []
    for item in raw.values():
        content = clean(item.get("content", ""))
        content = re.sub(r"^申报地区或单位[:：]\s*[^ ]+\s*", "", content)
        category = clean(item.get("type", "")) or "综合"
        city = city_of(item)
        lat, lng = CENTER.get(city, (30.9754, 112.2707))
        batch = batch_of(item.get("rx_time", ""))
        cut = 260
        end = content.find("。", 210, 340)
        if end != -1:
            cut = end + 1
        summary = content[:cut].rstrip()
        story = content[cut:1100].strip()
        if story:
            story = "…" + story
        records.append({
            "slug": f"ich-{item['id']}",
            "name": clean(item.get("title", "")),
            "nameEn": "",
            "category": category,
            "level": "国家级",
            "levelRank": 1,
            "batch": batch,
            "code": clean(item.get("num", "")),
            "region": re.sub(r"^湖北省", "", clean(item.get("province", ""))) or "湖北省",
            "city": city,
            "protectionUnit": clean(item.get("protect_unit", "")),
            "summary": summary,
            "story": story.rstrip("，。；; ") + ("…" if len(content) > 1100 else ""),
            "tags": [category, batch, re.sub(r"^湖北省", "", clean(item.get("province", ""))) or "湖北省"],
            "accent": ACCENT.get(category, "#78dfc2"),
            "sourceName": "中国非物质文化遗产网",
            "sourceUrl": f"https://www.ihchina.cn/project_details/{item['id']}.html",
            "verifiedAt": "2026-12-03",
            "lat": lat,
            "lng": lng,
            "geoPrecision": "city",
            "inheritors": [],
        })

    records.sort(key=lambda row: (row["category"], row["batch"], row["name"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(
            {
                "version": "2026-12-03.2",
                "source": "中国非物质文化遗产网·国家级非物质文化遗产代表性项目名录（湖北省，145 项）",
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
