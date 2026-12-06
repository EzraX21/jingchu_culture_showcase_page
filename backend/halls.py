"""UE 展厅资源管理与 APP↔UE 通信协议。

对应需求：
1. 资源分包按需下载 —— 每个展厅是独立子关卡，按画质档位分包，清单驱动下载。
2. APP↔UE 数据互通 —— 定义下行指令与上行事件的 JSON 协议，服务端做中转与桥接。
3. 画质分级 —— 每个资源包带 min_device_score，服务端按设备评分挑选合适档位。
4. 持久主大堂 + Level Streaming —— 每厅独立 level_name，可单独更新。
5. 资源版本清单 —— packages 带 hash/version，更新只换包不发新版 APP。
6. 游览模式配置在 APP 侧 —— tours 定义在各展厅，UE 只接收模式与点位。
7. 统一坐标体系 —— exhibit 同时有 virtual 与 physical 坐标 + anchor_id。
8. 虚拟/实体精灵逻辑分离 —— 服务端只统一下发点位，避障由各自端处理。
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import db

SEED_DIR = Path(__file__).resolve().parent / "seed"
SEED_VERSION = "2026-12-06.1"

TOUR_MODES = ("free", "spirit", "auto", "scholar")
QUALITY_ORDER = ("low", "medium", "high")


def quality_tiers() -> list[dict[str, Any]]:
    """画质分级表（问题 3）：告诉 APP 每档的渲染特性与推荐设备评分。"""
    seed = _read_seed("halls.json")
    return seed.get("qualityTiers") or []


def _read_seed(name: str) -> dict[str, Any]:
    path = SEED_DIR / name
    if not path.exists():
        return {"version": "", "halls": []}
    return json.loads(path.read_text(encoding="utf-8"))


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


# --------------------------------------------------------------------------- 种子导入


def _upsert_hall(hall: dict[str, Any]) -> None:
    now = _now()
    with db._lock, db.conn:
        db.conn.execute(
            """
            INSERT INTO halls
              (slug, name, summary, category, level_name, site_slug, city, map_anchor,
               hero_exhibit, seed_version, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
              name=excluded.name, summary=excluded.summary, category=excluded.category,
              level_name=excluded.level_name, site_slug=excluded.site_slug, city=excluded.city,
              map_anchor=excluded.map_anchor, hero_exhibit=excluded.hero_exhibit,
              seed_version=excluded.seed_version, updated_at=excluded.updated_at
            """,
            (
                hall["slug"],
                json.dumps(hall["name"], ensure_ascii=False),
                json.dumps(hall["summary"], ensure_ascii=False),
                hall.get("category") or "",
                hall["level_name"],
                hall.get("site_slug"),
                hall.get("city"),
                json.dumps(hall.get("map_anchor") or {}, ensure_ascii=False),
                hall.get("hero_exhibit"),
                SEED_VERSION,
                now,
                now,
            ),
        )

        # 资源包：整体替换该展厅的分包，保证与种子一致（版本随种子递增）
        db.conn.execute("DELETE FROM hall_packages WHERE hall_slug = ?", (hall["slug"],))
        for pkg in hall.get("packages", []):
            db.conn.execute(
                """
                INSERT INTO hall_packages
                  (hall_slug, quality, quality_label, url, size_mb, hash, features,
                   min_device_score, version, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    hall["slug"],
                    pkg["quality"],
                    json.dumps(pkg.get("quality_label") or {}, ensure_ascii=False),
                    pkg["url"],
                    int(pkg.get("size_mb") or 0),
                    pkg.get("hash") or "",
                    json.dumps(pkg.get("features") or [], ensure_ascii=False),
                    int(pkg.get("min_device_score") or 0),
                    SEED_VERSION,
                    now,
                ),
            )

        # 展品点位：整体替换
        db.conn.execute("DELETE FROM hall_exhibits WHERE hall_slug = ?", (hall["slug"],))
        for exhibit in hall.get("exhibits", []):
            db.conn.execute(
                """
                INSERT INTO hall_exhibits
                  (hall_slug, slug, name, heritage_slug, virtual_pos, physical_pos, anchor_id, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    hall["slug"],
                    exhibit["slug"],
                    json.dumps(exhibit["name"], ensure_ascii=False),
                    exhibit.get("heritage_slug"),
                    json.dumps(exhibit.get("virtual") or {}, ensure_ascii=False),
                    json.dumps(exhibit.get("physical") or {}, ensure_ascii=False),
                    exhibit.get("anchor_id") or "",
                    now,
                ),
            )

        # 游览模式：整体替换
        db.conn.execute("DELETE FROM hall_tours WHERE hall_slug = ?", (hall["slug"],))
        for tour in hall.get("tours", []):
            db.conn.execute(
                """
                INSERT INTO hall_tours (hall_slug, mode, name, waypoints, narration, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    hall["slug"],
                    tour["mode"],
                    json.dumps(tour.get("name") or {}, ensure_ascii=False),
                    json.dumps(tour.get("waypoints") or [], ensure_ascii=False),
                    json.dumps(tour.get("narration") or [], ensure_ascii=False),
                    now,
                ),
            )


def ensure_seed() -> None:
    """按版本幂等导入展厅种子。"""
    meta = db.conn.execute("SELECT value FROM app_meta WHERE key = 'halls_seed_version'").fetchone()
    if meta and meta["value"] == SEED_VERSION:
        return
    seed = _read_seed("halls.json")
    for hall in seed.get("halls", []):
        _upsert_hall(hall)
    with db._lock, db.conn:
        db.conn.execute(
            "INSERT INTO app_meta(key, value) VALUES('halls_seed_version', ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (SEED_VERSION,),
        )


# --------------------------------------------------------------------------- 序列化


def _j(raw: str | None, default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return default


def _package_row(row: Any) -> dict[str, Any]:
    return {
        "quality": row["quality"],
        "qualityLabel": _j(row["quality_label"], {}),
        "url": row["url"],
        "sizeMb": row["size_mb"],
        "hash": row["hash"],
        "features": _j(row["features"], []),
        "minDeviceScore": row["min_device_score"],
        "version": row["version"],
    }


def _exhibit_row(row: Any) -> dict[str, Any]:
    return {
        "slug": row["slug"],
        "name": _j(row["name"], {}),
        "heritageSlug": row["heritage_slug"],
        "virtual": _j(row["virtual_pos"], {}),
        "physical": _j(row["physical_pos"], {}),
        "anchorId": row["anchor_id"],
    }


def _tour_row(row: Any) -> dict[str, Any]:
    return {
        "mode": row["mode"],
        "name": _j(row["name"], {}),
        "waypoints": _j(row["waypoints"], []),
        "narration": _j(row["narration"], []),
    }


def _hall_row(row: Any, *, detail: bool = False) -> dict[str, Any]:
    payload = {
        "slug": row["slug"],
        "name": _j(row["name"], {}),
        "summary": _j(row["summary"], {}),
        "category": row["category"],
        "levelName": row["level_name"],
        "siteSlug": row["site_slug"],
        "city": row["city"],
        "mapAnchor": _j(row["map_anchor"], {}),
        "heroExhibit": row["hero_exhibit"],
        "seedVersion": row["seed_version"],
    }
    if detail:
        packages = db.conn.execute(
            "SELECT * FROM hall_packages WHERE hall_slug = ? ORDER BY min_device_score DESC",
            (row["slug"],),
        ).fetchall()
        exhibits = db.conn.execute(
            "SELECT * FROM hall_exhibits WHERE hall_slug = ? ORDER BY slug",
            (row["slug"],),
        ).fetchall()
        tours = db.conn.execute(
            "SELECT * FROM hall_tours WHERE hall_slug = ?",
            (row["slug"],),
        ).fetchall()
        payload["packages"] = [_package_row(p) for p in packages]
        payload["exhibits"] = [_exhibit_row(e) for e in exhibits]
        payload["tours"] = [_tour_row(t) for t in tours]
        payload["totalSizeMb"] = sum(p["size_mb"] for p in packages if p["quality"] == "high") or sum(
            p["size_mb"] for p in packages
        )
    return payload


# --------------------------------------------------------------------------- 查询


def list_halls() -> list[dict[str, Any]]:
    rows = db.conn.execute("SELECT * FROM halls ORDER BY slug").fetchall()
    return [_hall_row(r) for r in rows]


def get_hall(slug: str) -> dict[str, Any] | None:
    row = db.conn.execute("SELECT * FROM halls WHERE slug = ?", (slug,)).fetchone()
    return _hall_row(row, detail=True) if row else None


def hall_count() -> int:
    return db.conn.execute("SELECT COUNT(*) AS c FROM halls").fetchone()["c"]


def pick_package(hall: dict[str, Any], *, device_score: int) -> dict[str, Any] | None:
    """按设备评分挑选可用的最高画质分包（分包按 score 降序排列）。"""
    for package in hall.get("packages", []):
        if device_score >= package["minDeviceScore"]:
            return package
    packages = hall.get("packages", [])
    return packages[-1] if packages else None


def exhibit_by_anchor(hall_slug: str, anchor_id: str) -> dict[str, Any] | None:
    row = db.conn.execute(
        "SELECT * FROM hall_exhibits WHERE hall_slug = ? AND anchor_id = ?",
        (hall_slug, anchor_id),
    ).fetchone()
    return _exhibit_row(row) if row else None


def find_exhibit_by_slug(slug: str) -> dict[str, Any] | None:
    row = db.conn.execute("SELECT * FROM hall_exhibits WHERE slug = ?", (slug,)).fetchone()
    return _exhibit_row(row) if row else None


# --------------------------------------------------------------------------- APP↔UE 桥协议


def build_session_config(
    hall: dict[str, Any],
    *,
    language: str = "zh",
    quality: str | None = None,
    device_score: int = 100,
    mode: str = "free",
) -> dict[str, Any]:
    """下行指令：APP 打开某展厅时下发给 UE 的会话配置。

    UE 只负责按此配置加载子关卡、渲染、接收点位；文案与资料留在 APP 端。
    """
    packages = {p["quality"]: p for p in hall.get("packages", [])}
    chosen = packages.get(quality) if quality else pick_package(hall, device_score=device_score)
    if chosen is None:
        chosen = pick_package(hall, device_score=device_score)
    tour = next((t for t in hall.get("tours", []) if t["mode"] == mode), None)
    return {
        "protocol": "jingchu.ue.bridge/1",
        "sessionId": "ue-" + uuid.uuid4().hex[:12],
        "hallSlug": hall["slug"],
        "levelName": hall["levelName"],
        "language": language,
        "quality": chosen["quality"] if chosen else "low",
        "package": {
            "url": chosen["url"],
            "sizeMb": chosen["sizeMb"],
            "hash": chosen["hash"],
        }
        if chosen
        else None,
        "mode": mode,
        "tour": tour,
        # 展品点位：UE 用 anchorId 回传点击事件，APP 侧按 anchorId 查文案
        "anchors": [
            {
                "anchorId": e["anchorId"],
                "exhibitSlug": e["slug"],
                "virtual": e["virtual"],
                "label": e["name"].get(language) or e["name"].get("zh") or "",
            }
            for e in hall.get("exhibits", [])
        ],
        "issuedAt": _now(),
    }


def parse_ue_event(event: dict[str, Any]) -> dict[str, Any]:
    """解析 UE 上行事件，补上 APP 侧文案与资料链接（不在 UE 里硬写死）。"""
    event_type = str(event.get("type") or "").strip()
    hall_slug = str(event.get("hallSlug") or "").strip()
    anchor_id = str(event.get("anchorId") or "").strip()
    language = str(event.get("language") or "zh").strip()

    result: dict[str, Any] = {
        "received": True,
        "type": event_type,
        "hallSlug": hall_slug,
        "anchorId": anchor_id or None,
        "exhibit": None,
        "handled": False,
    }

    if event_type == "exhibit.clicked" and hall_slug and anchor_id:
        exhibit = exhibit_by_anchor(hall_slug, anchor_id)
        if exhibit:
            result["handled"] = True
            result["exhibit"] = {
                "slug": exhibit["slug"],
                "name": exhibit["name"].get(language) or exhibit["name"].get("zh") or "",
                "heritageSlug": exhibit["heritageSlug"],
                # APP 侧根据 heritageSlug 打开学术资料 / 讲解；UE 不持有文案
                "detailRoute": f"/api/heritage/{exhibit['heritageSlug']}" if exhibit["heritageSlug"] else None,
            }
    elif event_type in ("position", "spirit.position"):
        # 位置回传：用于虚拟精灵与实体精灵的坐标对齐（问题 7/8）
        result["handled"] = True
        result["virtual"] = event.get("virtual")
    elif event_type in ("mode.changed", "ready", "heartbeat"):
        result["handled"] = True

    return result


# --------------------------------------------------------------------------- 精灵导览（问题 7/8）


def spirit_route(hall_slug: str, mode: str = "spirit") -> dict[str, Any] | None:
    """返回导览路线。

    一套点位数据同时供给虚拟精灵与实体精灵：虚拟精灵走 UE NavMesh，
    实体悬浮精灵用自带感应避障，APP 只统一下发目标点位。
    """
    hall = get_hall(hall_slug)
    if not hall:
        return None
    tour = next((t for t in hall["tours"] if t["mode"] == mode), None)
    if tour is None:
        return None

    exhibits = {e["slug"]: e for e in hall["exhibits"]}
    steps = []
    for order, slug in enumerate(tour["waypoints"]):
        exhibit = exhibits.get(slug)
        if not exhibit:
            continue
        narration = next((n for n in tour["narration"] if n.get("at") == slug), None)
        steps.append(
            {
                "order": order,
                "exhibitSlug": slug,
                "anchorId": exhibit["anchorId"],
                "name": exhibit["name"],
                "narration": narration["text"] if narration else {},
                # 虚拟精灵：UE 内 NavMesh 寻路，只给场景坐标
                "virtual": {
                    "target": exhibit["virtual"],
                    "navigation": "navmesh",
                },
                # 实体悬浮精灵：自带感应模块避障，只给现实坐标与锚点
                "physical": {
                    "target": exhibit["physical"],
                    "anchorId": exhibit["anchorId"],
                    "navigation": "onboard-sensor",
                    "note": "实体精灵由设备端感应避障，APP 只下发点位",
                },
            }
        )
    return {
        "hallSlug": hall_slug,
        "mode": mode,
        "name": tour["name"],
        "steps": steps,
    }


def coordinate_map(hall_slug: str) -> dict[str, Any] | None:
    """统一坐标体系（问题 7）：虚拟坐标 ↔ 现实坐标 ↔ 锚点一一映射。"""
    hall = get_hall(hall_slug)
    if not hall:
        return None
    return {
        "hallSlug": hall_slug,
        "levelName": hall["levelName"],
        "mapAnchor": hall["mapAnchor"],
        "points": [
            {
                "anchorId": e["anchorId"],
                "exhibitSlug": e["slug"],
                "name": e["name"],
                "virtual": e["virtual"],
                "physical": e["physical"],
            }
            for e in hall["exhibits"]
        ],
    }
