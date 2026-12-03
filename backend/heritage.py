"""荆楚非遗名录：官方数据种子、查询与检索文档。

数据来源：中国非物质文化遗产网（ihchina.cn）国家级非物质文化遗产代表性项目名录，
湖北省共 145 项（含扩展项目）。种子只保留简介摘录、名录字段与官方详情链接，
不把官方全文复制进仓库；`story` 为首段摘录，用于详情页与检索。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import db

SEED_DIR = Path(__file__).resolve().parent / "seed"
SEED_VERSION = "2026-12-03.2"
INHERITOR_SEED_VERSION = "2026-12-03.2"
CATEGORY_ORDER = [
    "民间文学", "传统音乐", "传统舞蹈", "传统戏剧", "曲艺",
    "传统体育、游艺与杂技", "传统美术", "传统技艺", "传统医药", "民俗",
]
CATEGORY_CASE = "CASE category " + " ".join(
    f"WHEN '{name}' THEN {index}" for index, name in enumerate(CATEGORY_ORDER)
) + " ELSE 99 END"


def _read_seed(name: str) -> dict[str, Any]:
    path = SEED_DIR / name
    if not path.exists():
        return {"version": "", "items": []}
    return json.loads(path.read_text(encoding="utf-8"))


def _upsert_items(items: list[dict[str, Any]]) -> None:
    with db._lock, db.conn:
        for item in items:
            db.conn.execute(
                """
                INSERT INTO heritage_items
                  (slug, name, name_en, category, level, level_rank, batch, code, region, city,
                   protection_unit, summary, story, tags, accent, source_name, source_url,
                   verified_at, lat, lng, geo_precision, inheritors, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET
                  name=excluded.name, name_en=excluded.name_en, category=excluded.category,
                  level=excluded.level, level_rank=excluded.level_rank, batch=excluded.batch,
                  code=excluded.code, region=excluded.region, city=excluded.city,
                  protection_unit=excluded.protection_unit, summary=excluded.summary,
                  story=excluded.story, tags=excluded.tags, accent=excluded.accent,
                  source_name=excluded.source_name, source_url=excluded.source_url,
                  verified_at=excluded.verified_at, lat=excluded.lat, lng=excluded.lng,
                  geo_precision=excluded.geo_precision, inheritors=excluded.inheritors,
                  updated_at=excluded.updated_at
                """,
                (
                    item["slug"],
                    item["name"],
                    item.get("nameEn") or "",
                    item.get("category") or "",
                    item.get("level") or "国家级",
                    int(item.get("levelRank") or 1),
                    item.get("batch") or "",
                    item.get("code") or "",
                    item.get("region") or "",
                    item.get("city") or "",
                    item.get("protectionUnit") or "",
                    item.get("summary") or "",
                    item.get("story") or "",
                    json.dumps(item.get("tags") or [], ensure_ascii=False),
                    item.get("accent") or "#78dfc2",
                    item.get("sourceName") or "",
                    item.get("sourceUrl") or "",
                    item.get("verifiedAt") or "",
                    item.get("lat"),
                    item.get("lng"),
                    item.get("geoPrecision") or "city",
                    json.dumps(item.get("inheritors") or [], ensure_ascii=False),
                    db.now(),
                    db.now(),
                ),
            )


def _upsert_sites(sites: list[dict[str, Any]]) -> None:
    with db._lock, db.conn:
        for site in sites:
            db.conn.execute(
                """
                INSERT INTO heritage_sites
                  (slug, name, type, city, address, lat, lng, geo_precision, description,
                   tags, source_name, verified_at, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET
                  name=excluded.name, type=excluded.type, city=excluded.city,
                  address=excluded.address, lat=excluded.lat, lng=excluded.lng,
                  geo_precision=excluded.geo_precision, description=excluded.description,
                  tags=excluded.tags, source_name=excluded.source_name,
                  verified_at=excluded.verified_at, updated_at=excluded.updated_at
                """,
                (
                    site["slug"],
                    site["name"],
                    site.get("type") or "文化坐标",
                    site.get("city") or "",
                    site.get("address") or "",
                    site.get("lat"),
                    site.get("lng"),
                    site.get("geoPrecision") or "approx",
                    site.get("description") or "",
                    json.dumps(site.get("tags") or [], ensure_ascii=False),
                    site.get("sourceName") or "",
                    site.get("verifiedAt") or "",
                    db.now(),
                    db.now(),
                ),
            )


def _upsert_inheritors(items: list[dict[str, Any]]) -> None:
    with db._lock, db.conn:
        for item in items:
            db.conn.execute(
                """
                INSERT INTO inheritors
                  (slug, name, sex, nation, birth, category, project, project_num, batch,
                   region, city, bio, source_name, source_url, verified_at, heritage_slug,
                   created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET
                  name=excluded.name, sex=excluded.sex, nation=excluded.nation,
                  birth=excluded.birth, category=excluded.category, project=excluded.project,
                  project_num=excluded.project_num, batch=excluded.batch, region=excluded.region,
                  city=excluded.city, bio=excluded.bio, source_name=excluded.source_name,
                  source_url=excluded.source_url, verified_at=excluded.verified_at,
                  heritage_slug=excluded.heritage_slug, updated_at=excluded.updated_at
                """,
                (
                    item["slug"],
                    item["name"],
                    item.get("sex") or "",
                    item.get("nation") or "",
                    item.get("birth") or "",
                    item.get("category") or "",
                    item.get("project") or "",
                    item.get("projectNum") or "",
                    item.get("batch") or "",
                    item.get("region") or "",
                    item.get("city") or "",
                    item.get("bio") or "",
                    item.get("sourceName") or "",
                    item.get("sourceUrl") or "",
                    item.get("verifiedAt") or "",
                    item.get("heritageSlug"),
                    db.now(),
                    db.now(),
                ),
            )


def ensure_seed() -> None:
    """按版本幂等导入种子；版本不变时只做一次版本检查。"""
    meta = db.conn.execute("SELECT value FROM app_meta WHERE key = 'heritage_seed_version'").fetchone()
    inheritor_meta = db.conn.execute("SELECT value FROM app_meta WHERE key = 'inheritor_seed_version'").fetchone()
    if meta and meta["value"] == SEED_VERSION and inheritor_meta and inheritor_meta["value"] == INHERITOR_SEED_VERSION:
        return
    if not meta or meta["value"] != SEED_VERSION:
        heritage = _read_seed("heritage.json")
        sites = _read_seed("sites.json")
        if heritage.get("items"):
            _upsert_items(heritage["items"])
        if sites.get("items"):
            _upsert_sites(sites["items"])
        with db._lock, db.conn:
            db.conn.execute(
                "INSERT INTO app_meta(key, value) VALUES('heritage_seed_version', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (SEED_VERSION,),
            )
    if not inheritor_meta or inheritor_meta["value"] != INHERITOR_SEED_VERSION:
        inheritors = _read_seed("inheritors.json")
        if inheritors.get("items"):
            _upsert_inheritors(inheritors["items"])
        with db._lock, db.conn:
            db.conn.execute(
                "INSERT INTO app_meta(key, value) VALUES('inheritor_seed_version', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (INHERITOR_SEED_VERSION,),
            )


def _parse_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        value = json.loads(raw)
        return value if isinstance(value, list) else []
    except (TypeError, ValueError):
        return []


def _row_to_item(row: Any, *, detail: bool = False) -> dict[str, Any]:
    item = {
        "slug": row["slug"],
        "name": row["name"],
        "nameEn": row["name_en"] or "",
        "category": row["category"],
        "level": row["level"],
        "batch": row["batch"],
        "code": row["code"],
        "region": row["region"],
        "city": row["city"],
        "protectionUnit": row["protection_unit"] or "",
        "summary": row["summary"] or "",
        "tags": _parse_list(row["tags"]),
        "accent": row["accent"] or "#78dfc2",
        "sourceName": row["source_name"] or "",
        "sourceUrl": row["source_url"] or "",
        "verifiedAt": row["verified_at"] or "",
        "lat": row["lat"],
        "lng": row["lng"],
        "geoPrecision": row["geo_precision"] or "city",
        "inheritors": _parse_list(row["inheritors"]),
    }
    if detail:
        item["story"] = row["story"] or ""
    return item


def list_items(
    *,
    q: str = "",
    category: str = "",
    region: str = "",
    batch: str = "",
    level: str = "",
    limit: int = 24,
    offset: int = 0,
) -> dict[str, Any]:
    filters: list[str] = []
    params: list[Any] = []
    if q:
        filters.append(
            "(name LIKE ? OR summary LIKE ? OR region LIKE ? OR protection_unit LIKE ? OR tags LIKE ?)"
        )
        params.extend([f"%{q}%"] * 5)
    if category:
        filters.append("category = ?")
        params.append(category)
    if region:
        filters.append("region = ?")
        params.append(region)
    if batch:
        filters.append("batch = ?")
        params.append(batch)
    if level:
        filters.append("level = ?")
        params.append(level)
    where = f"WHERE {' AND '.join(filters)}" if filters else ""
    with db._lock:
        rows = db.conn.execute(
            f"SELECT * FROM heritage_items {where} ORDER BY level_rank, {CATEGORY_CASE}, batch, name LIMIT ? OFFSET ?",
            (*params, limit, offset),
        ).fetchall()
        total = db.conn.execute(
            f"SELECT COUNT(*) AS count FROM heritage_items {where}", tuple(params)
        ).fetchone()["count"]
        categories = db.conn.execute(
            f"SELECT category AS name, COUNT(*) AS count FROM heritage_items GROUP BY category ORDER BY {CATEGORY_CASE}"
        ).fetchall()
        regions = db.conn.execute(
            "SELECT region AS name, COUNT(*) AS count FROM heritage_items GROUP BY region ORDER BY count DESC"
        ).fetchall()
        batches = db.conn.execute(
            "SELECT batch AS name, COUNT(*) AS count FROM heritage_items GROUP BY batch ORDER BY name"
        ).fetchall()
        cities = db.conn.execute(
            "SELECT city AS name, COUNT(*) AS count FROM heritage_items GROUP BY city ORDER BY count DESC"
        ).fetchall()
    return {
        "total": total,
        "items": [_row_to_item(row) for row in rows],
        "limit": limit,
        "offset": offset,
        "facets": {
            "categories": [dict(row) for row in categories],
            "regions": [dict(row) for row in regions],
            "batches": [dict(row) for row in batches],
            "cities": [dict(row) for row in cities],
        },
        "stats": {
            "total": db.conn.execute("SELECT COUNT(*) AS count FROM heritage_items").fetchone()["count"],
            "categories": len(categories),
            "regions": len(regions),
            # “湖北省”是省级/跨地区项目的占位城市，不计入市州覆盖数。
            "cities": len([row for row in cities if row["name"] not in ("湖北省", "跨地区")]),
        },
    }


def get_item(slug: str) -> dict[str, Any] | None:
    with db._lock:
        row = db.conn.execute("SELECT * FROM heritage_items WHERE slug = ?", (slug,)).fetchone()
    if not row:
        return None
    item = _row_to_item(row, detail=True)
    item["inheritorRecords"] = for_heritage(slug)
    return item


def _inheritor_row(row: Any) -> dict[str, Any]:
    return {
        "slug": row["slug"],
        "name": row["name"],
        "sex": row["sex"] or "",
        "nation": row["nation"] or "",
        "birth": row["birth"] or "",
        "category": row["category"] or "",
        "project": row["project"] or "",
        "projectNum": row["project_num"] or "",
        "batch": row["batch"] or "",
        "region": row["region"] or "",
        "city": row["city"] or "",
        "bio": row["bio"] or "",
        "sourceName": row["source_name"] or "",
        "sourceUrl": row["source_url"] or "",
        "verifiedAt": row["verified_at"] or "",
        "heritageSlug": row["heritage_slug"],
    }


def list_inheritors(
    *, q: str = "", category: str = "", heritage_slug: str = "", city: str = "",
    limit: int = 16, offset: int = 0,
) -> dict[str, Any]:
    filters: list[str] = []
    params: list[Any] = []
    if q:
        filters.append("(name LIKE ? OR project LIKE ? OR bio LIKE ? OR region LIKE ?)")
        params.extend([f"%{q}%"] * 4)
    if category:
        filters.append("category = ?")
        params.append(category)
    if heritage_slug:
        filters.append("heritage_slug = ?")
        params.append(heritage_slug)
    if city:
        filters.append("city = ?")
        params.append(city)
    where = f"WHERE {' AND '.join(filters)}" if filters else ""
    with db._lock:
        rows = db.conn.execute(
            f"SELECT * FROM inheritors {where} ORDER BY category, project, name LIMIT ? OFFSET ?",
            (*params, limit, offset),
        ).fetchall()
        total = db.conn.execute(
            f"SELECT COUNT(*) AS count FROM inheritors {where}", tuple(params)
        ).fetchone()["count"]
        categories = db.conn.execute(
            "SELECT category AS name, COUNT(*) AS count FROM inheritors GROUP BY category ORDER BY count DESC"
        ).fetchall()
        cities = db.conn.execute(
            "SELECT city AS name, COUNT(*) AS count FROM inheritors GROUP BY city ORDER BY count DESC"
        ).fetchall()
    return {
        "total": total,
        "items": [_inheritor_row(row) for row in rows],
        "limit": limit,
        "offset": offset,
        "facets": {
            "categories": [dict(row) for row in categories],
            "cities": [dict(row) for row in cities],
        },
        "stats": {
            "total": db.conn.execute("SELECT COUNT(*) AS count FROM inheritors").fetchone()["count"],
            "categories": len(categories),
            "cities": len([row for row in cities if row["name"] not in ("", "湖北省")]),
        },
    }


def get_inheritor(slug: str) -> dict[str, Any] | None:
    with db._lock:
        row = db.conn.execute("SELECT * FROM inheritors WHERE slug = ?", (slug,)).fetchone()
    return _inheritor_row(row) if row else None


def for_heritage(heritage_slug: str) -> list[dict[str, Any]]:
    with db._lock:
        rows = db.conn.execute(
            "SELECT * FROM inheritors WHERE heritage_slug = ? ORDER BY name", (heritage_slug,)
        ).fetchall()
    return [_inheritor_row(row) for row in rows]


def list_sites(*, city: str = "", type: str = "") -> dict[str, Any]:
    filters: list[str] = []
    params: list[Any] = []
    if city:
        filters.append("city = ?")
        params.append(city)
    if type:
        filters.append("type = ?")
        params.append(type)
    where = f"WHERE {' AND '.join(filters)}" if filters else ""
    with db._lock:
        rows = db.conn.execute(
            f"SELECT * FROM heritage_sites {where} ORDER BY city, name", tuple(params)
        ).fetchall()
        items = []
        for row in rows:
            related = db.conn.execute(
                "SELECT slug, name FROM heritage_items WHERE city = ? ORDER BY level_rank, name LIMIT 3",
                (row["city"],),
            ).fetchall()
            items.append(
                {
                    "slug": row["slug"],
                    "name": row["name"],
                    "type": row["type"],
                    "city": row["city"],
                    "address": row["address"] or "",
                    "lat": row["lat"],
                    "lng": row["lng"],
                    "geoPrecision": row["geo_precision"] or "approx",
                    "description": row["description"] or "",
                    "tags": _parse_list(row["tags"]),
                    "sourceName": row["source_name"] or "",
                    "verifiedAt": row["verified_at"] or "",
                    "relatedHeritage": [dict(item) for item in related],
                }
            )
        cities = db.conn.execute(
            "SELECT city AS name, COUNT(*) AS count FROM heritage_sites GROUP BY city ORDER BY count DESC"
        ).fetchall()
    return {"total": len(items), "items": items, "cities": [dict(row) for row in cities]}


def retrieval_documents() -> list[dict[str, Any]]:
    """把名录转成可检索的伪 chunk；material_id=0 表示不是上传资料。"""
    with db._lock:
        rows = db.conn.execute(
            f"""
            SELECT slug, name, category, batch, region, protection_unit, summary, story, source_url
            FROM heritage_items ORDER BY level_rank, {CATEGORY_CASE}, name
            """
        ).fetchall()
    documents = []
    for row in rows:
        text = (
            f"{row['name']}。类别：{row['category']}；批次：{row['batch']}；"
            f"地区：{row['region']}；保护单位：{row['protection_unit'] or '未标注'}。"
            f"简介：{row['summary']} {row['story'][:260]}"
        )
        documents.append(
            {
                "chunk_id": f"heritage-{row['slug']}",
                "material_id": 0,
                "idx": 0,
                "text": text,
                "start_sec": None,
                "title": row["name"],
                "category": row["category"],
                "source_type": "heritage",
                "heritage_id": row["slug"],
                "source_url": row["source_url"],
                "region": row["region"],
            }
        )
    return documents


def count() -> int:
    with db._lock:
        return int(db.conn.execute("SELECT COUNT(*) AS count FROM heritage_items").fetchone()["count"])


def site_count() -> int:
    with db._lock:
        return int(db.conn.execute("SELECT COUNT(*) AS count FROM heritage_sites").fetchone()["count"])


def overview_document() -> dict[str, Any]:
    """总览型问题（有哪些 / 名录 / 代表性）使用一条聚合文档，避免只命中某个冷门项目。"""
    with db._lock:
        total = db.conn.execute("SELECT COUNT(*) AS count FROM heritage_items").fetchone()["count"]
        rows = db.conn.execute(
            "SELECT category, COUNT(*) AS count FROM heritage_items GROUP BY category ORDER BY count DESC"
        ).fetchall()
        examples = db.conn.execute(
            "SELECT name, category, region FROM heritage_items WHERE name IN "
            "('汉绣','漆器髹饰技艺（楚式漆器髹饰技艺）','青铜器制作技艺（青铜编钟制作技艺）','端午节（屈原故里端午习俗）','黄梅戏','武当武术') "
            "ORDER BY name"
        ).fetchall()
    categories = "、".join(f"{row['category']}{row['count']}项" for row in rows)
    sample = "、".join(f"{row['name']}（{row['region']}）" for row in examples)
    return {
        "chunk_id": "heritage-overview",
        "material_id": 0,
        "idx": 0,
        "text": (
            f"荆楚非遗名录总览：湖北现有国家级非物质文化遗产代表性项目{total}项，"
            f"涵盖{categories}。代表性项目包括{sample}。"
            "名录字段包含名称、类别、批次、编号、申报地区、保护单位和官方详情链接；"
            "省级项目与传承人信息仍在持续接入。"
        ),
        "start_sec": None,
        "title": "荆楚非遗名录总览",
        "category": "名录总览",
        "source_type": "heritage",
        "heritage_id": "overview",
        "source_url": "https://www.ihchina.cn/project.html",
        "region": "湖北省",
    }


def site_documents() -> list[dict[str, Any]]:
    """把文化坐标变成可检索文档，让“博物馆在哪里”这类问题能落到地图。"""
    with db._lock:
        rows = db.conn.execute(
            "SELECT slug, name, type, city, address, lat, lng, description, source_name FROM heritage_sites"
        ).fetchall()
    documents = []
    for row in rows:
        documents.append(
            {
                "chunk_id": f"site-{row['slug']}",
                "material_id": 0,
                "idx": 0,
                "text": (
                    f"{row['name']}（{row['type']}，{row['city']}）。地址：{row['address'] or '待核验'}。"
                    f"{row['description']} 坐标为{row['lat']},{row['lng']}（近似定位，导航前请核实）。"
                ),
                "start_sec": None,
                "title": row["name"],
                "category": "文化坐标",
                "source_type": "site",
                "site_id": row["slug"],
                "source_url": "",
                "region": row["city"],
            }
        )
    return documents
