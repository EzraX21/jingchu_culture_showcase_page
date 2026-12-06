"""UE 展厅资源清单与 APP↔UE 桥协议测试。

覆盖 8 个需求的落地约束：
1/4/5 分包与版本清单、2 桥协议双向、3 画质分级、6 游览模式、7 坐标映射、8 精灵点位。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from . import main

# 只读测试：展厅种子在 main 导入时已幂等写入，测试不新增任何数据。
@pytest.fixture(scope="module")
def client():
    return TestClient(main.app)


def test_halls_seeded(client):
    resp = client.get("/api/halls")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 3
    slug = {item["slug"] for item in body["items"]}
    assert {"hall-bronze", "hall-lacquer", "hall-textile"} <= slug


def test_hall_detail_has_packages_exhibits_tours(client):
    resp = client.get("/api/halls/hall-bronze")
    assert resp.status_code == 200
    hall = resp.json()
    # 问题 1/4/5：独立子关卡 + 分档资源包 + 版本
    assert hall["levelName"].startswith("/Game/Halls/")
    qualities = [p["quality"] for p in hall["packages"]]
    assert set(qualities) == {"low", "medium", "high"}
    for package in hall["packages"]:
        assert package["url"].endswith(".pak")
        assert package["sizeMb"] > 0
        assert package["hash"]
    # 问题 7：展品同时具备虚拟与现实坐标与锚点
    for exhibit in hall["exhibits"]:
        assert exhibit["anchorId"]
        assert exhibit["virtual"]
        assert exhibit["physical"]
    # 问题 6：四类游览模式
    assert {t["mode"] for t in hall["tours"]} == {"free", "spirit", "auto", "scholar"}


def test_hall_size_decreases_with_quality(client):
    hall = client.get("/api/halls/hall-bronze").json()
    sizes = {p["quality"]: p["sizeMb"] for p in hall["packages"]}
    assert sizes["high"] > sizes["medium"] > sizes["low"]


def test_session_picks_quality_by_device_score(client):
    # 问题 3：低分设备拿到 low 包，高分设备拿到 high 包
    low = client.get("/api/halls/hall-bronze/session?deviceScore=10").json()
    high = client.get("/api/halls/hall-bronze/session?deviceScore=95").json()
    assert low["quality"] == "low"
    assert high["quality"] == "high"
    assert low["package"]["sizeMb"] < high["package"]["sizeMb"]


def test_session_force_quality(client):
    # 问题 3：允许用户手动锁画质
    resp = client.get("/api/halls/hall-lacquer/session?quality=medium&deviceScore=95")
    assert resp.json()["quality"] == "medium"


def test_session_carries_mode_and_anchors(client):
    resp = client.get("/api/halls/hall-bronze/session?mode=spirit&language=en")
    assert resp.status_code == 200
    cfg = resp.json()
    assert cfg["protocol"] == "jingchu.ue.bridge/1"
    assert cfg["mode"] == "spirit"
    assert cfg["tour"] is not None
    assert cfg["tour"]["waypoints"]
    # 问题 2：锚点带虚拟坐标，UE 只回传 anchorId
    assert cfg["anchors"]
    for anchor in cfg["anchors"]:
        assert anchor["anchorId"]
        assert "virtual" in anchor


def test_ue_exhibit_click_returns_app_side_copy(client):
    # 问题 2：UE 回传点击 -> APP 补文案与资料链接，文案不在 UE 里硬写死
    anchor = client.get("/api/halls/hall-bronze").json()["exhibits"][0]["anchorId"]
    resp = client.post(
        "/api/ue/event",
        json={"type": "exhibit.clicked", "hallSlug": "hall-bronze", "anchorId": anchor, "language": "zh"},
    )
    assert resp.status_code == 200
    event = resp.json()
    assert event["handled"] is True
    assert event["exhibit"]["slug"] == "exhibit-bells"
    assert event["exhibit"]["name"]
    assert event["exhibit"]["detailRoute"].startswith("/api/heritage/")


def test_ue_event_position_is_accepted(client):
    # 问题 7/8：位置回传用于虚拟/实体精灵坐标对齐
    resp = client.post(
        "/api/ue/event",
        json={"type": "position", "hallSlug": "hall-bronze", "virtual": {"x": 1.0, "y": 0.0, "z": -2.0}},
    )
    assert resp.status_code == 200
    assert resp.json()["handled"] is True


def test_ue_event_unknown_anchor_not_handled(client):
    resp = client.post(
        "/api/ue/event",
        json={"type": "exhibit.clicked", "hallSlug": "hall-bronze", "anchorId": "A-NOPE", "language": "zh"},
    )
    assert resp.status_code == 200
    assert resp.json()["handled"] is False
    assert resp.json()["exhibit"] is None


def test_hall_not_found(client):
    assert client.get("/api/halls/no-such-hall").status_code == 404
    assert client.get("/api/halls/no-such-hall/session").status_code == 404


def test_quality_enum_rejected(client):
    assert client.get("/api/halls/hall-bronze/session?quality=ultra").status_code == 422
    assert client.get("/api/halls/hall-bronze/session?mode=party").status_code == 422


def test_hall_levels_are_distinct(client):
    # 问题 4：每个展厅独立子关卡，可单独打包/更新
    levels = set()
    for slug in ("hall-bronze", "hall-lacquer", "hall-textile"):
        levels.add(client.get(f"/api/halls/{slug}").json()["levelName"])
    assert len(levels) == 3


def test_package_versions_present(client):
    # 问题 5：资源清单带版本，更新只换包
    hall = client.get("/api/halls/hall-bronze").json()
    for package in hall["packages"]:
        assert package["version"]


# ---------------------------------------------------------------- 画质分级 / 坐标 / 导览


def test_quality_tiers(client):
    # 问题 3：画质分级要明确 Lumen/Nanite 与目标帧率
    tiers = client.get("/api/quality/tiers").json()["tiers"]
    ids = {t["id"] for t in tiers}
    assert ids == {"high", "medium", "low"}
    by_id = {t["id"]: t for t in tiers}
    assert by_id["high"]["lumen"] is True
    assert by_id["high"]["nanite"] is True
    assert by_id["medium"]["lumen"] is False
    assert by_id["high"]["targetFps"] > by_id["low"]["targetFps"]
    assert by_id["high"]["resolutionScale"] > by_id["low"]["resolutionScale"]


def test_coordinate_map_maps_virtual_to_physical(client):
    # 问题 7：同一套点位同时给虚拟与实体精灵
    data = client.get("/api/halls/hall-bronze/coordinates").json()
    assert data["points"]
    for point in data["points"]:
        assert point["anchorId"]
        assert point["virtual"]
        assert point["physical"]
        assert point["physical"].get("zone")


def test_spirit_route_separates_virtual_and_physical(client):
    # 问题 8：虚拟精灵走 NavMesh，实体精灵用自带感应
    route = client.get("/api/halls/hall-bronze/spirit-route?mode=spirit").json()
    assert route["mode"] == "spirit"
    assert route["steps"]
    for step in route["steps"]:
        assert step["virtual"]["navigation"] == "navmesh"
        assert step["physical"]["navigation"] == "onboard-sensor"
        assert step["physical"]["anchorId"] == step["anchorId"]


def test_spirit_route_unknown_hall(client):
    assert client.get("/api/halls/nope/spirit-route").status_code == 404
    assert client.get("/api/halls/nope/coordinates").status_code == 404


# ---------------------------------------------------------------- 双向桥会话


def test_bridge_session_roundtrip(client):
    # 问题 2：建会话 -> 下发指令 -> UE 拉取 -> UE 上报事件 -> APP 拉取
    created = client.post(
        "/api/bridge/sessions",
        json={"hallSlug": "hall-bronze", "language": "zh", "deviceScore": 90, "mode": "spirit"},
    )
    assert created.status_code == 201
    session_id = created.json()["sessionId"]
    assert created.json()["config"]["quality"] == "high"

    # APP 下发切换语言
    cmd = client.post(
        f"/api/bridge/sessions/{session_id}/commands",
        json={"type": "set.language", "payload": {"language": "en"}},
    )
    assert cmd.status_code == 200
    assert cmd.json()["seq"] >= 1

    # UE 拉取指令
    polled = client.get(f"/api/bridge/sessions/{session_id}/commands?after=0").json()
    assert any(c["type"] == "set.language" for c in polled["items"])

    # 会话配置已同步为英文
    snapshot = client.get(f"/api/bridge/sessions/{session_id}").json()
    assert snapshot["config"]["language"] == "en"

    # UE 上报展品点击
    anchor = client.get("/api/halls/hall-bronze").json()["exhibits"][0]["anchorId"]
    event = client.post(
        f"/api/bridge/sessions/{session_id}/events",
        json={"type": "exhibit.clicked", "hallSlug": "hall-bronze", "anchorId": anchor, "language": "en"},
    )
    assert event.status_code == 201
    assert event.json()["event"]["handled"] is True

    # APP 拉取事件
    events = client.get(f"/api/bridge/sessions/{session_id}/events?after=0").json()
    assert events["items"]
    assert events["items"][0]["event"]["exhibit"]["slug"] == "exhibit-bells"


def test_bridge_session_not_found(client):
    assert client.get("/api/bridge/sessions/ue-nope").status_code == 404
    assert client.post("/api/bridge/sessions/ue-nope/commands", json={"type": "set.language"}).status_code == 404


def test_bridge_drop_session(client):
    created = client.post("/api/bridge/sessions", json={"hallSlug": "hall-lacquer"})
    session_id = created.json()["sessionId"]
    assert client.delete(f"/api/bridge/sessions/{session_id}").json()["ok"] is True
    assert client.get(f"/api/bridge/sessions/{session_id}").status_code == 404


def test_bridge_quality_command_switches_package(client):
    created = client.post("/api/bridge/sessions", json={"hallSlug": "hall-bronze", "quality": "low"})
    session_id = created.json()["sessionId"]
    assert created.json()["config"]["quality"] == "low"
    client.post(
        f"/api/bridge/sessions/{session_id}/commands",
        json={"type": "set.quality", "payload": {"quality": "high"}},
    )
    snapshot = client.get(f"/api/bridge/sessions/{session_id}").json()
    assert snapshot["config"]["quality"] == "high"
    assert snapshot["config"]["package"]["sizeMb"] > 1000


# ---------------------------------------------------------------- WebSocket 实时双向


def test_bridge_websocket_roundtrip(client):
    # 问题 2：WS 上同时支持下行 command 与上行 event
    created = client.post("/api/bridge/sessions", json={"hallSlug": "hall-bronze"})
    session_id = created.json()["sessionId"]

    with client.websocket_connect(f"/api/bridge/ws/{session_id}") as ws:
        ws.send_json({"kind": "command", "type": "set.language", "payload": {"language": "en"}})
        reply = ws.receive_json()
        assert reply["ok"] is True
        assert reply["record"]["type"] == "set.language"

        anchor = client.get("/api/halls/hall-bronze").json()["exhibits"][0]["anchorId"]
        ws.send_json(
            {
                "kind": "event",
                "event": {"type": "exhibit.clicked", "hallSlug": "hall-bronze", "anchorId": anchor},
            }
        )
        reply = ws.receive_json()
        assert reply["ok"] is True
        assert reply["record"]["event"]["handled"] is True
        assert reply["record"]["event"]["exhibit"]["slug"] == "exhibit-bells"

    # WS 结束后，配置已同步为英文
    snapshot = client.get(f"/api/bridge/sessions/{session_id}").json()
    assert snapshot["config"]["language"] == "en"


def test_bridge_websocket_unknown_session_rejected(client):
    with pytest.raises(Exception):
        with client.websocket_connect("/api/bridge/ws/ue-nope") as ws:
            ws.receive_json()


# ---------------------------------------------------------------- 清单 ETag / 签名下载


def test_manifest_etag_and_304(client):
    first = client.get("/api/halls/hall-bronze/manifest")
    assert first.status_code == 200
    etag = first.headers["ETag"]
    assert etag.startswith('W/"')
    body = first.json()
    assert body["hallSlug"] == "hall-bronze"
    assert body["etag"] == etag
    assert {p["quality"] for p in body["packages"]} == {"low", "medium", "high"}
    # 清单不含签名参数，保持稳定
    assert all("exp=" not in p["url"] and "sig=" not in p["url"] for p in body["packages"])

    again = client.get("/api/halls/hall-bronze/manifest", headers={"If-None-Match": etag})
    assert again.status_code == 304


def test_manifest_unknown_hall(client):
    assert client.get("/api/halls/nope/manifest").status_code == 404


def test_signed_download_and_verify(client):
    signed = client.get("/api/halls/hall-bronze/packages/high/download").json()
    assert signed["expiresAt"] > 0 and signed["ttl"] > 0
    assert "exp=" in signed["url"] and "sig=" in signed["url"]
    assert signed["sizeMb"] > 0 and signed["hash"]

    manifest = client.get("/api/halls/hall-bronze/manifest").json()
    high_url = next(p["url"] for p in manifest["packages"] if p["quality"] == "high")
    verify = client.get(
        "/api/halls/hall-bronze/packages/high/download/verify",
        params={"url": high_url, "exp": signed["expiresAt"], "sig": signed["signature"]},
    )
    assert verify.status_code == 200
    assert verify.json()["valid"] is True


def test_signed_download_rejects_tampering(client):
    signed = client.get("/api/halls/hall-lacquer/packages/medium/download").json()
    tampered = client.get(
        "/api/halls/hall-lacquer/packages/medium/download/verify",
        params={"url": "https://evil.example.com/x.pak",
                "exp": signed["expiresAt"], "sig": signed["signature"]},
    ).json()
    assert tampered["valid"] is False


def test_signed_download_expiry(client):
    from backend import halls

    past = int(__import__("time").time()) - 10
    sig = halls._sign("https://cdn.example.com/x.pak", past)
    result = client.get(
        "/api/halls/hall-bronze/packages/low/download/verify",
        params={"url": "https://cdn.example.com/x.pak", "exp": past, "sig": sig},
    ).json()
    assert result["valid"] is False


def test_session_package_url_is_signed(client):
    cfg = client.get("/api/halls/hall-bronze/session").json()
    assert "exp=" in cfg["package"]["url"] and "sig=" in cfg["package"]["url"]
    assert cfg["package"]["expiresAt"] > 0


def test_download_unknown_quality_rejected(client):
    assert client.get("/api/halls/hall-bronze/packages/ultra/download").status_code == 422


# ---------------------------------------------------------------- 后台 OTA 更新（鉴权 + 审计）


@pytest.fixture()
def admin_env(monkeypatch):
    from backend import config

    monkeypatch.setattr(config, "ADMIN_TOKEN", "test-admin-token")
    monkeypatch.setattr(config, "ADMIN_ENABLED", True)
    return {"Authorization": "Bearer test-admin-token"}


def _snapshot_package(client, hall_slug, quality):
    hall = client.get(f"/api/halls/{hall_slug}").json()
    return next(p for p in hall["packages"] if p["quality"] == quality)


def test_admin_requires_token(client, admin_env):
    # 无令牌
    resp = client.post(
        "/api/admin/halls/hall-bronze/packages/low",
        json={"url": "https://cdn.example.com/a.pak", "sizeMb": 10, "hash": "sha256:abcdef123456"},
    )
    assert resp.status_code == 401
    # 错误令牌
    resp = client.post(
        "/api/admin/halls/hall-bronze/packages/low",
        json={"url": "https://cdn.example.com/a.pak", "sizeMb": 10, "hash": "sha256:abcdef123456"},
        headers={"Authorization": "Bearer wrong"},
    )
    assert resp.status_code == 401


def test_admin_disabled_returns_503(client, monkeypatch):
    from backend import config

    monkeypatch.setattr(config, "ADMIN_ENABLED", False)
    resp = client.post(
        "/api/admin/halls/hall-bronze/packages/low",
        json={"url": "https://cdn.example.com/a.pak", "sizeMb": 10, "hash": "sha256:abcdef123456"},
    )
    assert resp.status_code == 503


def test_admin_publish_bumps_version_and_audits(client, admin_env):
    original = _snapshot_package(client, "hall-lacquer", "medium")
    try:
        resp = client.post(
            "/api/admin/halls/hall-lacquer/packages/medium",
            json={
                "url": "https://cdn.example.com/ue/halls/lacquer/medium-v99.pak",
                "sizeMb": 650,
                "hash": "sha256:lacquer-medium-v99",
                "note": "测试发布",
            },
            headers=admin_env,
        )
        assert resp.status_code == 200
        updated = resp.json()
        assert updated["sizeMb"] == 650
        assert updated["hash"] == "sha256:lacquer-medium-v99"
        assert updated["version"] != original["version"]

        # 清单 ETag 应随内容变化
        manifest = client.get("/api/halls/hall-lacquer/manifest")
        assert any(p["hash"] == "sha256:lacquer-medium-v99" for p in manifest.json()["packages"])

        history = client.get("/api/admin/halls/hall-lacquer/packages", headers=admin_env).json()
        assert history["items"]
        assert history["items"][0]["toVersion"] == updated["version"]
        assert history["items"][0]["note"] == "测试发布"
        assert history["items"][0]["actor"] == "admin"
    finally:
        # 还原，避免影响其它用例
        from backend import halls

        halls.publish_package(
            "hall-lacquer", "medium",
            url=original["url"], size_mb=original["sizeMb"], digest=original["hash"],
            version=original["version"], actor="test-cleanup",
        )


def test_admin_publish_rejects_bad_url(client, admin_env):
    resp = client.post(
        "/api/admin/halls/hall-bronze/packages/low",
        json={"url": "javascript:alert(1)", "sizeMb": 10, "hash": "sha256:abcdef123456"},
        headers=admin_env,
    )
    assert resp.status_code == 422


def test_admin_publish_unknown_hall(client, admin_env):
    resp = client.post(
        "/api/admin/nope/packages/low",
        json={"url": "https://cdn.example.com/a.pak", "sizeMb": 10, "hash": "sha256:abcdef123456"},
        headers=admin_env,
    )
    assert resp.status_code == 404


# ---------------------------------------------------------------- 桥的工程约束


def test_bridge_command_idempotent(client):
    created = client.post("/api/bridge/sessions", json={"hallSlug": "hall-bronze"})
    session_id = created.json()["sessionId"]
    body = {"type": "set.language", "payload": {"language": "en"}, "clientId": "abc-123"}
    first = client.post(f"/api/bridge/sessions/{session_id}/commands", json=body).json()
    second = client.post(f"/api/bridge/sessions/{session_id}/commands", json=body).json()
    assert first["seq"] == second["seq"]

    commands = client.get(f"/api/bridge/sessions/{session_id}/commands?after=0").json()["items"]
    assert len([c for c in commands if c["type"] == "set.language"]) == 1


def test_bridge_session_expiry(client, monkeypatch):
    from backend import bridge

    created = client.post("/api/bridge/sessions", json={"hallSlug": "hall-bronze"})
    session_id = created.json()["sessionId"]
    # 手动把会话置为过期
    with bridge._LOCK:
        bridge._SESSIONS[session_id]["expiresAt"] = 0
    assert client.get(f"/api/bridge/sessions/{session_id}").status_code == 404


def test_bridge_max_sessions_evicts(client, monkeypatch):
    from backend import bridge, config

    monkeypatch.setattr(config, "BRIDGE_MAX_SESSIONS", 3)
    with bridge._LOCK:
        bridge._SESSIONS.clear()
    for _ in range(5):
        client.post("/api/bridge/sessions", json={"hallSlug": "hall-bronze"})
    with bridge._LOCK:
        assert len(bridge._SESSIONS) <= 3
        bridge._SESSIONS.clear()


def test_all_halls_seeded_and_links_valid(client):
    """8 个展厅、24 个展品，且每个展品都能关联到真实名录条目。"""
    halls = client.get("/api/halls").json()
    assert halls["total"] >= 8
    slugs = {h["slug"] for h in halls["items"]}
    assert {"hall-bronze", "hall-lacquer", "hall-textile", "hall-opera",
            "hall-music", "hall-dance", "hall-festival", "hall-craft"} <= slugs

    total_exhibits = 0
    for slug in sorted(slugs):
        detail = client.get(f"/api/halls/{slug}").json()
        assert detail["levelName"].startswith("/Game/Halls/")
        for exhibit in detail["exhibits"]:
            total_exhibits += 1
            assert exhibit["heritageSlug"], f"{slug}/{exhibit['slug']} 缺关联名录"
            # 关联的名录条目必须真实存在
            assert client.get(f"/api/heritage/{exhibit['heritageSlug']}").status_code == 200
    assert total_exhibits >= 24


def test_each_hall_has_four_tour_modes(client):
    for slug in ("hall-opera", "hall-music", "hall-dance", "hall-festival", "hall-craft"):
        detail = client.get(f"/api/halls/{slug}").json()
        assert {t["mode"] for t in detail["tours"]} == {"free", "spirit", "auto", "scholar"}
        assert detail["packages"]


def test_admin_rate_limited(client, admin_env, monkeypatch):
    from backend import config, ratelimit

    monkeypatch.setattr(config, "ADMIN_RATE_LIMIT", 2)
    monkeypatch.setattr(config, "ADMIN_RATE_WINDOW", 60)
    ratelimit.reset()
    codes = [
        client.get("/api/admin/halls/hall-bronze/packages", headers=admin_env).status_code
        for _ in range(4)
    ]
    assert codes[0] == 200 and codes[1] == 200
    assert 429 in codes[2:]
    ratelimit.reset()


def test_access_log_request_id_header(client):
    resp = client.get("/api/health")
    assert resp.headers.get("X-Request-ID")
    # 客户端传入的 request id 会被沿用，便于链路追踪
    resp2 = client.get("/api/health", headers={"X-Request-ID": "trace-abc"})
    assert resp2.headers["X-Request-ID"] == "trace-abc"
