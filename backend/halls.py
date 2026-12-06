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

import base64
import hashlib
import hmac
import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from . import config, db

SEED_DIR = Path(__file__).resolve().parent / "seed"
SEED_VERSION = "2026-12-06.2"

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
    # 最佳实践：会话只下发短时效签名链接，不暴露长期可用的裸链
    signed = sign_package(chosen["url"]) if chosen else None
    return {
        "protocol": "jingchu.ue.bridge/1",
        "sessionId": "ue-" + uuid.uuid4().hex[:12],
        "hallSlug": hall["slug"],
        "levelName": hall["levelName"],
        "language": language,
        "quality": chosen["quality"] if chosen else "low",
        "package": {
            "url": signed["url"],
            "sizeMb": chosen["sizeMb"],
            "hash": chosen["hash"],
            "version": chosen["version"],
            "expiresAt": signed["expiresAt"],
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


# --------------------------------------------------------------------------- 资源清单（ETag 缓存）

_MANIFEST_FIELDS = ("quality", "url", "sizeMb", "hash", "version")


def _canonical_manifest(hall: dict[str, Any]) -> dict[str, Any]:
    """清单的稳定表示：只含分发需要的字段，顺序固定，便于计算 ETag。"""
    packages = sorted(hall.get("packages", []), key=lambda p: QUALITY_ORDER.index(p["quality"]))
    return {
        "hallSlug": hall["slug"],
        "levelName": hall["levelName"],
        "seedVersion": hall["seedVersion"],
        "packages": [{field: p[field] for field in _MANIFEST_FIELDS} for p in packages],
    }


def manifest(hall: dict[str, Any]) -> dict[str, Any]:
    """展厅资源清单 + 强 ETag。

    ETag 由规范化 JSON 的 sha256 得出，包内容不变则 ETag 不变，
    客户端可用 If-None-Match 拿 304，避免重复传输清单。
    """
    payload = _canonical_manifest(hall)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    etag = 'W/"' + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32] + '"'
    return {**payload, "etag": etag}


# --------------------------------------------------------------------------- 签名下载链接


def _sign(url: str, expires_at: int) -> str:
    message = f"{url}|{expires_at}".encode("utf-8")
    digest = hmac.new(config.PACKAGE_SIGNING_KEY.encode("utf-8"), message, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def sign_package(url: str, *, ttl: int | None = None) -> dict[str, Any]:
    """为资源包生成短时效签名 URL。

    最佳实践：清单里只放稳定的原始地址，真正下载用短时效签名链接，
    既可防止裸链被长期盗用，也便于吊销与灰度。
    """
    ttl = int(ttl if ttl is not None else config.PACKAGE_URL_TTL)
    expires_at = int(time.time()) + ttl
    signature = _sign(url, expires_at)
    separator = "&" if "?" in url else "?"
    return {
        "url": f"{url}{separator}exp={expires_at}&sig={signature}",
        "expiresAt": expires_at,
        "ttl": ttl,
        "signature": signature,
        "ephemeralKey": config.PACKAGE_SIGNING_EPHEMERAL,
    }


def verify_signature(url: str, expires_at: Any, signature: str) -> bool:
    """校验签名链接是否有效（未过期且签名匹配）。"""
    if not url or not signature:
        return False
    try:
        expires = int(expires_at)
    except (TypeError, ValueError):
        return False
    if expires < int(time.time()):
        return False
    expected = _sign(url, expires)
    return hmac.compare_digest(expected, str(signature))


def package_for(hall: dict[str, Any], quality: str) -> dict[str, Any] | None:
    return next((p for p in hall.get("packages", []) if p["quality"] == quality), None)


# --------------------------------------------------------------------------- OTA 资源更新（带审计）


def _bump_version(version: str) -> str:
    """把末尾序号 +1，如 2026-12-06.1 -> 2026-12-06.2。"""
    head, _, tail = version.rpartition(".")
    if not head:
        return version + ".1"
    try:
        return f"{head}.{int(tail) + 1}"
    except ValueError:
        return version + ".1"


def validate_package_url(url: str) -> str | None:
    """只接受 http(s) 绝对地址，避免注入 javascript: / file: 等。"""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return "资源地址必须是 http(s) 绝对地址"
    return None


def publish_package(
    hall_slug: str,
    quality: str,
    *,
    url: str,
    size_mb: int,
    digest: str,
    version: str | None = None,
    actor: str = "",
    note: str = "",
) -> dict[str, Any] | None:
    """发布新的资源包版本：只替换对应档位，无需发新版 APP（问题 5）。

    返回更新后的资源包；展厅不存在返回 None，档位不存在抛 KeyError。
    """
    hall = get_hall(hall_slug)
    if hall is None:
        return None
    current = package_for(hall, quality)
    if current is None:
        raise KeyError(quality)

    new_version = (version or "").strip() or _bump_version(current["version"] or "0")
    now = _now()
    with db._lock, db.conn:
        db.conn.execute(
            """
            UPDATE hall_packages
               SET url = ?, size_mb = ?, hash = ?, version = ?, updated_at = ?
             WHERE hall_slug = ? AND quality = ?
            """,
            (url, int(size_mb), digest, new_version, now, hall_slug, quality),
        )
        db.conn.execute(
            """
            INSERT INTO hall_package_audit
              (hall_slug, quality, from_version, to_version, url, size_mb, hash, actor, note, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (hall_slug, quality, current["version"], new_version, url, int(size_mb), digest, actor, note, now),
        )

    updated = get_hall(hall_slug)
    return package_for(updated, quality) if updated else None


def package_history(hall_slug: str, limit: int = 20) -> list[dict[str, Any]]:
    rows = db.conn.execute(
        """
        SELECT * FROM hall_package_audit
         WHERE hall_slug = ?
         ORDER BY id DESC
         LIMIT ?
        """,
        (hall_slug, max(1, min(int(limit), 200))),
    ).fetchall()
    return [
        {
            "id": row["id"],
            "hallSlug": row["hall_slug"],
            "quality": row["quality"],
            "fromVersion": row["from_version"],
            "toVersion": row["to_version"],
            "url": row["url"],
            "sizeMb": row["size_mb"],
            "hash": row["hash"],
            "actor": row["actor"],
            "note": row["note"],
            "createdAt": row["created_at"],
        }
        for row in rows
    ]
