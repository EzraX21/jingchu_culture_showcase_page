"""AI 策展人：按参观时长、兴趣门类与城市生成可执行的观展路线。

设计原则：
- 结果可执行：每站给出展厅/展品、建议停留时长、讲解脚本与导航入口
- 不做黑箱：评分规则写在这里，按兴趣命中数与展品密度排序
- 无大模型也能用：纯规则生成；配置了 LLM 时可在此基础上再润色
"""

from __future__ import annotations

from typing import Any

from . import db, halls

MIN_STOP_MINUTES = 6
MAX_STOPS = 12


def _exhibit_category(heritage_slug: str | None) -> str:
    if not heritage_slug:
        return ""
    with db._lock:
        row = db.conn.execute(
            "SELECT category FROM heritage_items WHERE slug = ?", (heritage_slug,)
        ).fetchone()
    return row["category"] if row else ""


def _site_rows(city: str) -> list[Any]:
    with db._lock:
        if city:
            return db.conn.execute(
                "SELECT slug, name, city, type, lat, lng, description FROM heritage_sites WHERE city = ? LIMIT 6",
                (city,),
            ).fetchall()
        return db.conn.execute(
            "SELECT slug, name, city, type, lat, lng, description FROM heritage_sites LIMIT 6"
        ).fetchall()


def plan(
    *,
    minutes: int = 120,
    interests: list[str] | None = None,
    city: str = "",
    language: str = "zh",
    include_sites: bool = True,
) -> dict[str, Any]:
    minutes = max(30, min(int(minutes), 480))
    interests = [item for item in (interests or []) if item]

    all_halls = halls.list_halls()
    scored: list[tuple[float, dict[str, Any], list[dict[str, Any]]]] = []
    for hall in all_halls:
        detail = halls.get_hall(hall["slug"])
        if not detail:
            continue
        exhibits = detail["exhibits"]
        matched = []
        for exhibit in exhibits:
            category = _exhibit_category(exhibit["heritageSlug"])
            if not interests or category in interests:
                matched.append({**exhibit, "category": category})
        if not matched:
            continue
        # 评分：兴趣命中数为主，展厅展品密度为辅
        score = len(matched) * 2 + len(exhibits) * 0.3
        scored.append((score, detail, matched))

    scored.sort(key=lambda item: item[0], reverse=True)

    # 按剩余时间装填站点
    stops: list[dict[str, Any]] = []
    budget = minutes
    for _, hall, matched in scored:
        if budget < MIN_STOP_MINUTES or len(stops) >= MAX_STOPS:
            break
        per_stop = max(MIN_STOP_MINUTES, min(18, budget // max(1, len(matched))))
        for exhibit in matched:
            if budget < MIN_STOP_MINUTES or len(stops) >= MAX_STOPS:
                break
            dwell = min(per_stop, budget)
            budget -= dwell
            stops.append(
                {
                    "order": len(stops) + 1,
                    "kind": "exhibit",
                    "hallSlug": hall["slug"],
                    "hallName": hall["name"].get(language) or hall["name"].get("zh", ""),
                    "anchorId": exhibit["anchorId"],
                    "exhibitSlug": exhibit["slug"],
                    "title": exhibit["name"].get(language) or exhibit["name"].get("zh", ""),
                    "category": exhibit.get("category", ""),
                    "minutes": dwell,
                    "heritageSlug": exhibit["heritageSlug"],
                    "narration": _narration(exhibit, hall, language),
                }
            )

    if include_sites and budget >= MIN_STOP_MINUTES:
        for site in _site_rows(city):
            if budget < MIN_STOP_MINUTES or len(stops) >= MAX_STOPS:
                break
            dwell = min(12, budget)
            budget -= dwell
            stops.append(
                {
                    "order": len(stops) + 1,
                    "kind": "site",
                    "siteSlug": site["slug"],
                    "title": site["name"],
                    "city": site["city"],
                    "type": site["type"],
                    "minutes": dwell,
                    "lat": site["lat"],
                    "lng": site["lng"],
                    "narration": site["description"] or "",
                }
            )

    total = sum(stop["minutes"] for stop in stops)
    return {
        "minutes": minutes,
        "totalMinutes": total,
        "interests": interests,
        "city": city or None,
        "stops": stops,
        "summary": _summary(stops, interests, language),
        "note": "路线由规则生成：按兴趣门类命中数与展品密度排序，停留时长按剩余时间均分。",
    }


def _narration(exhibit: dict[str, Any], hall: dict[str, Any], language: str) -> str:
    name = exhibit["name"].get(language) or exhibit["name"].get("zh", "")
    summary = hall["summary"].get(language) or hall["summary"].get("zh", "")
    if language == "en":
        return f"{name}: {summary}"
    return f"{name}——{summary}"


def _summary(stops: list[dict[str, Any]], interests: list[str], language: str) -> str:
    exhibit_count = sum(1 for stop in stops if stop["kind"] == "exhibit")
    site_count = sum(1 for stop in stops if stop["kind"] == "site")
    if language == "en":
        return f"{exhibit_count} exhibits and {site_count} sites, about {sum(s['minutes'] for s in stops)} minutes."
    focus = "、".join(interests) if interests else "全部门类"
    return f"共 {exhibit_count} 个展品、{site_count} 个文化坐标，约 {sum(s['minutes'] for s in stops)} 分钟；关注方向：{focus}。"
