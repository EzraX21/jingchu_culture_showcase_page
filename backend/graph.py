"""文化基因图谱：项目 ↔ 传承人 ↔ 门类 ↔ 地域 的关系网络。

数据全部来自本地 SQLite（中国非物质文化遗产网官方名录 + 传承人档案），
不做推测性关联：边只表示「该传承人对应此项目」「该项目申报地在此城市」。
"""

from __future__ import annotations

from typing import Any

from . import db


def _rows(sql: str, params: tuple = ()) -> list[Any]:
    with db._lock:
        return db.conn.execute(sql, params).fetchall()


def build_graph(*, category: str = "", limit: int = 80) -> dict[str, Any]:
    """构建图谱。

    - 不指定 category 时：以门类为枢纽，每个门类下挂项目（受 limit 约束）
    - 指定 category 时：只展开该门类
    """
    limit = max(6, min(int(limit), 200))

    if category:
        items = _rows(
            "SELECT slug, name, category, city FROM heritage_items WHERE category = ? ORDER BY name LIMIT ?",
            (category, limit),
        )
    else:
        items = _rows(
            "SELECT slug, name, category, city FROM heritage_items ORDER BY category, name LIMIT ?",
            (limit,),
        )

    heritage_slugs = [row["slug"] for row in items]
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add_node(node_id: str, kind: str, label: str, **meta: Any) -> None:
        if node_id in seen:
            return
        seen.add(node_id)
        nodes.append({"id": node_id, "type": kind, "label": label, **meta})

    categories: dict[str, int] = {}
    cities: dict[str, int] = {}

    for row in items:
        cat = row["category"] or "未分类"
        city = row["city"] or "未知"
        add_node(f"h:{row['slug']}", "heritage", row["name"], slug=row["slug"], category=cat, city=city)
        categories[cat] = categories.get(cat, 0) + 1
        cities[city] = cities.get(city, 0) + 1
        edges.append({"source": f"h:{row['slug']}", "target": f"c:{cat}", "type": "belongs"})
        edges.append({"source": f"h:{row['slug']}", "target": f"p:{city}", "type": "located"})

    for cat, count in categories.items():
        add_node(f"c:{cat}", "category", cat, count=count)
    for city, count in cities.items():
        add_node(f"p:{city}", "city", city, count=count)

    if heritage_slugs:
        placeholders = ",".join("?" for _ in heritage_slugs)
        inheritors = _rows(
            f"""
            SELECT slug, name, project, heritage_slug, city
              FROM inheritors
             WHERE heritage_slug IN ({placeholders})
             LIMIT 400
            """,
            tuple(heritage_slugs),
        )
        for row in inheritors:
            add_node(f"i:{row['slug']}", "inheritor", row["name"], slug=row["slug"], project=row["project"] or "")
            edges.append({"source": f"i:{row['slug']}", "target": f"h:{row['heritage_slug']}", "type": "inherits"})
    else:
        inheritors = []

    stats = {
        "heritage": len(items),
        "inheritors": len(inheritors),
        "categories": len(categories),
        "cities": len(cities),
        "nodes": len(nodes),
        "edges": len(edges),
    }
    return {
        "nodes": nodes,
        "edges": edges,
        "stats": stats,
        "category": category or None,
        "note": "边仅表示官方档案中的既有关系：传承人—项目、项目—申报地、项目—门类。",
    }
