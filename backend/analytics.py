"""轻量内容运营看板：数据完整度、问答质量与内容缺口。

不引入额外埋点表，先利用已有的名录、传承人、资料与 ask_logs 做可解释的只读统计。
"""

from __future__ import annotations

from typing import Any

from . import db


def _pct(part: int, total: int) -> float:
    return round(part / total, 3) if total else 0.0


def summary() -> dict[str, Any]:
    with db._lock:
        heritage_total = db.conn.execute("SELECT COUNT(*) AS c FROM heritage_items").fetchone()["c"]
        source_ok = db.conn.execute(
            "SELECT COUNT(*) AS c FROM heritage_items WHERE source_url IS NOT NULL AND source_url != ''"
        ).fetchone()["c"]
        summary_ok = db.conn.execute(
            "SELECT COUNT(*) AS c FROM heritage_items WHERE summary IS NOT NULL AND summary != ''"
        ).fetchone()["c"]
        unit_ok = db.conn.execute(
            "SELECT COUNT(*) AS c FROM heritage_items WHERE protection_unit IS NOT NULL AND protection_unit != ''"
        ).fetchone()["c"]
        linked = db.conn.execute(
            "SELECT COUNT(DISTINCT heritage_slug) AS c FROM inheritors WHERE heritage_slug IS NOT NULL"
        ).fetchone()["c"]
        inheritors = db.conn.execute("SELECT COUNT(*) AS c FROM inheritors").fetchone()["c"]
        sites = db.conn.execute("SELECT COUNT(*) AS c FROM heritage_sites").fetchone()["c"]
        materials = db.conn.execute("SELECT COUNT(*) AS c FROM materials").fetchone()["c"]
        questions = db.conn.execute("SELECT COUNT(*) AS c FROM ask_logs").fetchone()["c"]
        zero_citations = db.conn.execute(
            "SELECT COUNT(*) AS c FROM ask_logs WHERE citations IS NULL OR citations = '[]'"
        ).fetchone()["c"]
        recent_questions = db.conn.execute(
            "SELECT COUNT(*) AS c FROM ask_logs WHERE substr(created_at, 1, 10) >= date('now', '-7 days')"
        ).fetchone()["c"]
        top_questions = db.conn.execute(
            """
            SELECT question, COUNT(*) AS count, MAX(created_at) AS last_at
            FROM ask_logs GROUP BY question ORDER BY count DESC, last_at DESC LIMIT 6
            """
        ).fetchall()
        categories = db.conn.execute(
            """
            SELECT category AS name, COUNT(*) AS count FROM heritage_items
            GROUP BY category ORDER BY count DESC
            """
        ).fetchall()
        no_inheritor = db.conn.execute(
            """
            SELECT h.slug, h.name, h.category FROM heritage_items h
            LEFT JOIN inheritors i ON i.heritage_slug = h.slug
            WHERE i.slug IS NULL ORDER BY h.category, h.name LIMIT 8
            """
        ).fetchall()
        no_story = db.conn.execute(
            "SELECT COUNT(*) AS c FROM heritage_items WHERE story IS NULL OR story = ''"
        ).fetchone()["c"]

    return {
        "content": {
            "heritage": heritage_total,
            "inheritors": inheritors,
            "sites": sites,
            "materials": materials,
            "questions": questions,
        },
        "quality": {
            "sourcePct": _pct(source_ok, heritage_total),
            "summaryPct": _pct(summary_ok, heritage_total),
            "protectionUnitPct": _pct(unit_ok, heritage_total),
            "inheritorLinkedPct": _pct(linked, heritage_total),
            "noStory": no_story,
        },
        "questions": {
            "zeroCitation": zero_citations,
            "recent7d": recent_questions,
            "top": [dict(row) for row in top_questions],
        },
        "categories": [dict(row) for row in categories],
        "gaps": {
            "noInheritor": [dict(row) for row in no_inheritor],
            "note": "按项目—传承人关联统计；没有关联不代表该项目没有传承人，只代表尚未导入/匹配。",
        },
    }
