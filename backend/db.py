"""SQLite 数据访问层（数据库位于根目录 data/heritage.db）。"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

from . import config

_lock = threading.RLock()

conn = sqlite3.connect(config.DB_PATH, check_same_thread=False)
conn.row_factory = sqlite3.Row
conn.execute("PRAGMA journal_mode = WAL")
conn.execute("PRAGMA foreign_keys = ON")

conn.executescript(
    """
    CREATE TABLE IF NOT EXISTS materials (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      title TEXT NOT NULL,
      source_type TEXT NOT NULL,
      source_name TEXT NOT NULL,
      stored_path TEXT,
      sha256 TEXT UNIQUE,
      size INTEGER NOT NULL DEFAULT 0,
      char_count INTEGER NOT NULL DEFAULT 0,
      chunk_count INTEGER NOT NULL DEFAULT 0,
      summary TEXT,
      keywords TEXT,
      category TEXT,
      lang TEXT,
      status TEXT NOT NULL DEFAULT 'pending',
      enrich_mode TEXT,
      error TEXT,
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS chunks (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      material_id INTEGER NOT NULL REFERENCES materials(id) ON DELETE CASCADE,
      idx INTEGER NOT NULL,
      text TEXT NOT NULL,
      char_count INTEGER NOT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_chunks_material ON chunks(material_id);

    CREATE TABLE IF NOT EXISTS chapters (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      material_id INTEGER NOT NULL REFERENCES materials(id) ON DELETE CASCADE,
      idx INTEGER NOT NULL,
      start_sec REAL NOT NULL DEFAULT 0,
      end_sec REAL NOT NULL DEFAULT 0,
      title TEXT,
      summary TEXT,
      points TEXT,
      text TEXT NOT NULL,
      created_at TEXT NOT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_chapters_material ON chapters(material_id);

    CREATE TABLE IF NOT EXISTS ask_logs (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      question TEXT NOT NULL,
      answer TEXT NOT NULL,
      mode TEXT NOT NULL,
      citations TEXT,
      elapsed_ms INTEGER NOT NULL DEFAULT 0,
      created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS heritage_items (
      slug TEXT PRIMARY KEY,
      name TEXT NOT NULL,
      name_en TEXT,
      category TEXT NOT NULL,
      level TEXT NOT NULL DEFAULT '国家级',
      level_rank INTEGER NOT NULL DEFAULT 1,
      batch TEXT,
      code TEXT,
      region TEXT,
      city TEXT,
      protection_unit TEXT,
      summary TEXT,
      story TEXT,
      tags TEXT,
      accent TEXT,
      source_name TEXT,
      source_url TEXT,
      verified_at TEXT,
      lat REAL,
      lng REAL,
      geo_precision TEXT,
      inheritors TEXT,
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_heritage_category ON heritage_items(category);
    CREATE INDEX IF NOT EXISTS idx_heritage_region ON heritage_items(region);
    CREATE INDEX IF NOT EXISTS idx_heritage_city ON heritage_items(city);

    CREATE TABLE IF NOT EXISTS heritage_sites (
      slug TEXT PRIMARY KEY,
      name TEXT NOT NULL,
      type TEXT,
      city TEXT,
      address TEXT,
      lat REAL,
      lng REAL,
      geo_precision TEXT,
      description TEXT,
      tags TEXT,
      source_name TEXT,
      verified_at TEXT,
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_sites_city ON heritage_sites(city);

    CREATE TABLE IF NOT EXISTS inheritors (
      slug TEXT PRIMARY KEY,
      name TEXT NOT NULL,
      sex TEXT,
      nation TEXT,
      birth TEXT,
      category TEXT,
      project TEXT,
      project_num TEXT,
      batch TEXT,
      region TEXT,
      city TEXT,
      bio TEXT,
      source_name TEXT,
      source_url TEXT,
      verified_at TEXT,
      heritage_slug TEXT REFERENCES heritage_items(slug) ON DELETE SET NULL,
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_inheritors_heritage ON inheritors(heritage_slug);
    CREATE INDEX IF NOT EXISTS idx_inheritors_category ON inheritors(category);

    CREATE TABLE IF NOT EXISTS app_meta (
      key TEXT PRIMARY KEY,
      value TEXT
    );

    -- UE 展厅：每个展厅是一个独立子关卡（Level Streaming），可单独更新
    CREATE TABLE IF NOT EXISTS halls (
      slug TEXT PRIMARY KEY,
      name TEXT NOT NULL,
      summary TEXT,
      category TEXT,
      level_name TEXT NOT NULL,
      site_slug TEXT,
      city TEXT,
      map_anchor TEXT,
      hero_exhibit TEXT,
      seed_version TEXT,
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL
    );

    -- 展厅资源分包：按画质档位拆分，按需下载，带版本与校验
    CREATE TABLE IF NOT EXISTS hall_packages (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      hall_slug TEXT NOT NULL REFERENCES halls(slug) ON DELETE CASCADE,
      quality TEXT NOT NULL,
      quality_label TEXT,
      url TEXT NOT NULL,
      size_mb INTEGER NOT NULL DEFAULT 0,
      hash TEXT,
      features TEXT,
      min_device_score INTEGER NOT NULL DEFAULT 0,
      version TEXT,
      updated_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_packages_hall ON hall_packages(hall_slug);

    -- 展品点位：虚拟坐标 + 现实坐标 + 锚点 ID，统一一套坐标体系
    CREATE TABLE IF NOT EXISTS hall_exhibits (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      hall_slug TEXT NOT NULL REFERENCES halls(slug) ON DELETE CASCADE,
      slug TEXT NOT NULL,
      name TEXT,
      heritage_slug TEXT,
      virtual_pos TEXT,
      physical_pos TEXT,
      anchor_id TEXT,
      updated_at TEXT NOT NULL,
      UNIQUE(hall_slug, slug)
    );
    CREATE INDEX IF NOT EXISTS idx_exhibits_hall ON hall_exhibits(hall_slug);
    CREATE INDEX IF NOT EXISTS idx_exhibits_anchor ON hall_exhibits(hall_slug, anchor_id);

    -- 游览模式与讲解脚本：配置在 APP 侧，UE 只接收指令
    CREATE TABLE IF NOT EXISTS hall_tours (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      hall_slug TEXT NOT NULL REFERENCES halls(slug) ON DELETE CASCADE,
      mode TEXT NOT NULL,
      name TEXT,
      waypoints TEXT,
      narration TEXT,
      updated_at TEXT NOT NULL,
      UNIQUE(hall_slug, mode)
    );
    CREATE INDEX IF NOT EXISTS idx_tours_hall ON hall_tours(hall_slug);

    -- 资源包更新审计：谁在什么时候把哪个包换成了哪个版本
    CREATE TABLE IF NOT EXISTS hall_package_audit (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      hall_slug TEXT NOT NULL,
      quality TEXT NOT NULL,
      from_version TEXT,
      to_version TEXT NOT NULL,
      url TEXT NOT NULL,
      size_mb INTEGER NOT NULL,
      hash TEXT NOT NULL,
      actor TEXT,
      note TEXT,
      created_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_package_audit_hall ON hall_package_audit(hall_slug, created_at);
    """
)


def _ensure_column(table: str, column: str, definition: str) -> None:
    with _lock:
        existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        if column not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {definition}")
            conn.commit()


_ensure_column("materials", "duration_sec", "duration_sec REAL")
_ensure_column("chunks", "start_sec", "start_sec REAL")


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _row(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row else None


def _parse_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, list) else []
    except (TypeError, ValueError):
        return []


def find_material_by_hash(sha256: str) -> dict[str, Any] | None:
    with _lock:
        return _row(conn.execute("SELECT * FROM materials WHERE sha256 = ?", (sha256,)).fetchone())


def insert_material(
    *,
    title: str,
    source_type: str,
    source_name: str,
    stored_path: str | None,
    sha256: str,
    size: int,
    char_count: int,
    chunk_count: int,
    status: str = "pending",
) -> int:
    timestamp = now()
    with _lock, conn:
        cursor = conn.execute(
            """
            INSERT INTO materials
              (title, source_type, source_name, stored_path, sha256, size, char_count, chunk_count, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (title, source_type, source_name, stored_path, sha256, size, char_count, chunk_count, status, timestamp, timestamp),
        )
        return int(cursor.lastrowid)


def insert_chunks(material_id: int, chunks: Sequence[Any]) -> None:
    with _lock, conn:
        for index, chunk in enumerate(chunks):
            if isinstance(chunk, str):
                text, start_sec = chunk, None
            else:
                text = str(chunk.get("text") or "")
                start = chunk.get("start_sec", chunk.get("startSec"))
                start_sec = float(start) if isinstance(start, (int, float)) else None
            if not text:
                continue
            conn.execute(
                "INSERT INTO chunks (material_id, idx, text, char_count, start_sec) VALUES (?, ?, ?, ?, ?)",
                (material_id, index, text, len(text), start_sec),
            )


def update_material_progress(
    material_id: int,
    *,
    char_count: int | None = None,
    chunk_count: int | None = None,
    duration_sec: float | None = None,
    status: str | None = None,
    error: str | None = None,
) -> None:
    with _lock, conn:
        conn.execute(
            """
            UPDATE materials
            SET char_count = COALESCE(?, char_count),
                chunk_count = COALESCE(?, chunk_count),
                duration_sec = COALESCE(?, duration_sec),
                status = COALESCE(?, status),
                error = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (char_count, chunk_count, duration_sec, status, error, now(), material_id),
        )


def insert_chapters(material_id: int, chapters: Sequence[dict[str, Any]]) -> None:
    with _lock, conn:
        conn.execute("DELETE FROM chapters WHERE material_id = ?", (material_id,))
        for index, chapter in enumerate(chapters):
            conn.execute(
                """
                INSERT INTO chapters (material_id, idx, start_sec, end_sec, title, summary, points, text, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    material_id,
                    chapter.get("idx", index),
                    float(chapter.get("start_sec", chapter.get("startSec", 0)) or 0),
                    float(chapter.get("end_sec", chapter.get("endSec", 0)) or 0),
                    chapter.get("title"),
                    chapter.get("summary"),
                    json.dumps(chapter["points"], ensure_ascii=False) if chapter.get("points") else None,
                    chapter["text"],
                    now(),
                ),
            )


def _chapter_row(row: sqlite3.Row) -> dict[str, Any]:
    item = dict(row)
    item["points"] = _parse_list(item.get("points"))
    return item


def get_chapters_by_material(material_id: int) -> list[dict[str, Any]]:
    with _lock:
        rows = conn.execute(
            """
            SELECT id, material_id, idx, start_sec, end_sec, title, summary, points, text
            FROM chapters WHERE material_id = ? ORDER BY idx
            """,
            (material_id,),
        ).fetchall()
    return [_chapter_row(row) for row in rows]


def list_chapters(
    *, category: str = "", material_id: int = 0, limit: int = 50, offset: int = 0
) -> dict[str, Any]:
    filters: list[str] = []
    params: list[Any] = []
    if category:
        filters.append("m.category = ?")
        params.append(category)
    if material_id:
        filters.append("c.material_id = ?")
        params.append(material_id)
    where = f"WHERE {' AND '.join(filters)}" if filters else ""
    with _lock:
        rows = conn.execute(
            f"""
            SELECT c.id, c.material_id, c.idx, c.start_sec, c.end_sec, c.title, c.summary, c.points, c.text,
                   m.title AS material_title, m.category, m.source_type, m.duration_sec
            FROM chapters c JOIN materials m ON m.id = c.material_id
            {where} ORDER BY c.material_id DESC, c.idx ASC LIMIT ? OFFSET ?
            """,
            (*params, limit, offset),
        ).fetchall()
        total = conn.execute(
            f"SELECT COUNT(*) AS count FROM chapters c JOIN materials m ON m.id = c.material_id {where}",
            tuple(params),
        ).fetchone()["count"]
    return {"total": total, "items": [_chapter_row(row) for row in rows]}


def update_enrichment(
    material_id: int,
    *,
    title: str | None = None,
    summary: str | None = None,
    keywords: list[str] | None = None,
    category: str | None = None,
    lang: str | None = None,
    status: str,
    mode: str | None,
    error: str | None = None,
) -> None:
    with _lock, conn:
        conn.execute(
            """
            UPDATE materials
            SET title = COALESCE(?, title), summary = ?, keywords = ?, category = ?, lang = ?,
                status = ?, enrich_mode = ?, error = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                title,
                summary,
                json.dumps(keywords, ensure_ascii=False) if keywords else None,
                category,
                lang,
                status,
                mode,
                error,
                now(),
                material_id,
            ),
        )


def list_materials(*, q: str = "", type: str = "", limit: int = 20, offset: int = 0) -> dict[str, Any]:
    filters: list[str] = []
    params: list[Any] = []
    if q:
        filters.append("(title LIKE ? OR summary LIKE ? OR source_name LIKE ?)")
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
    if type:
        filters.append("source_type = ?")
        params.append(type)
    where = f"WHERE {' AND '.join(filters)}" if filters else ""
    with _lock:
        rows = conn.execute(
            f"""
            SELECT id, title, source_type, source_name, size, char_count, chunk_count, duration_sec,
                   (SELECT COUNT(*) FROM chapters WHERE chapters.material_id = materials.id) AS chapter_count,
                   summary, keywords, category, status, enrich_mode, error, created_at
            FROM materials {where} ORDER BY id DESC LIMIT ? OFFSET ?
            """,
            (*params, limit, offset),
        ).fetchall()
        total = conn.execute(f"SELECT COUNT(*) AS count FROM materials {where}", tuple(params)).fetchone()["count"]
    items = []
    for row in rows:
        item = dict(row)
        item["keywords"] = _parse_list(item.get("keywords"))
        items.append(item)
    return {"total": total, "items": items}


def get_material(material_id: int) -> dict[str, Any] | None:
    with _lock:
        row = conn.execute("SELECT * FROM materials WHERE id = ?", (material_id,)).fetchone()
        if not row:
            return None
        chapter_count = conn.execute(
            "SELECT COUNT(*) AS count FROM chapters WHERE material_id = ?", (material_id,)
        ).fetchone()["count"]
    item = dict(row)
    item["keywords"] = _parse_list(item.get("keywords"))
    item["chapter_count"] = chapter_count
    return item


def get_chunks(material_id: int) -> list[dict[str, Any]]:
    with _lock:
        rows = conn.execute(
            "SELECT id, idx, text, char_count, start_sec FROM chunks WHERE material_id = ? ORDER BY idx",
            (material_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_retrieval_pool(material_ids: Sequence[int] | None = None) -> list[dict[str, Any]]:
    base = """
        SELECT c.id AS chunk_id, c.material_id, c.idx, c.text, c.start_sec, m.title, m.category
        FROM chunks c JOIN materials m ON m.id = c.material_id
    """
    with _lock:
        if material_ids:
            placeholders = ",".join("?" for _ in material_ids)
            rows = conn.execute(f"{base} WHERE c.material_id IN ({placeholders})", tuple(material_ids)).fetchall()
        else:
            rows = conn.execute(base).fetchall()
    return [dict(row) for row in rows]


def delete_material(material_id: int) -> bool:
    with _lock, conn:
        row = conn.execute("SELECT stored_path FROM materials WHERE id = ?", (material_id,)).fetchone()
        if not row:
            return False
        conn.execute("DELETE FROM materials WHERE id = ?", (material_id,))
    stored_path = row["stored_path"]
    if stored_path:
        Path(stored_path).unlink(missing_ok=True)
    return True


def log_ask(*, question: str, answer: str, mode: str, citations: Iterable[dict], elapsed_ms: int) -> None:
    with _lock, conn:
        conn.execute(
            "INSERT INTO ask_logs (question, answer, mode, citations, elapsed_ms, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                question,
                answer,
                mode,
                json.dumps(list(citations), ensure_ascii=False),
                elapsed_ms,
                now(),
            ),
        )


def recent_asks(limit: int = 20) -> list[dict[str, Any]]:
    with _lock:
        rows = conn.execute(
            "SELECT id, question, answer, mode, citations, elapsed_ms, created_at FROM ask_logs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    items = []
    for row in rows:
        item = dict(row)
        item["citations"] = _parse_list(item.get("citations"))
        items.append(item)
    return items


def get_stats() -> dict[str, Any]:
    with _lock:
        totals = conn.execute(
            "SELECT COUNT(*) AS count, COALESCE(SUM(char_count),0) AS chars, COALESCE(SUM(chunk_count),0) AS chunks FROM materials"
        ).fetchone()
        by_type = conn.execute(
            "SELECT source_type AS type, COUNT(*) AS count FROM materials GROUP BY source_type"
        ).fetchall()
        pending = conn.execute(
            "SELECT COUNT(*) AS count FROM materials WHERE status IN ('pending', 'extracting')"
        ).fetchone()["count"]
        questions = conn.execute("SELECT COUNT(*) AS count FROM ask_logs").fetchone()["count"]
        chapters = conn.execute("SELECT COUNT(*) AS count FROM chapters").fetchone()["count"]
    heritage = conn.execute("SELECT COUNT(*) AS count FROM heritage_items").fetchone()["count"]
    sites = conn.execute("SELECT COUNT(*) AS count FROM heritage_sites").fetchone()["count"]
    inheritors = conn.execute("SELECT COUNT(*) AS count FROM inheritors").fetchone()["count"]
    return {
        "materials": totals["count"],
        "characters": totals["chars"],
        "chunks": totals["chunks"],
        "chapters": chapters,
        "heritage": heritage,
        "sites": sites,
        "inheritors": inheritors,
        "pending": pending,
        "questions": questions,
        "byType": [dict(row) for row in by_type],
    }


def ids_by_status(status: str) -> list[int]:
    with _lock:
        rows = conn.execute("SELECT id FROM materials WHERE status = ? ORDER BY id", (status,)).fetchall()
    return [int(row["id"]) for row in rows]
