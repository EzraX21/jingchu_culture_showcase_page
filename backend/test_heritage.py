"""非遗名录、文化坐标与名录增强问答的契约测试。

不写入名录数据；问答测试写入的 ask_logs 在每个用例后清理。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from . import db, main

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def _isolate_ask_history():
    yield
    with db._lock, db.conn:
        db.conn.execute("DELETE FROM ask_logs")


def test_heritage_catalogue_contract():
    resp = client.get("/api/heritage?limit=5")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["total"] == 145
    assert body["stats"]["total"] == 145
    assert body["stats"]["categories"] == 10
    assert len(body["facets"]["categories"]) == 10
    assert len(body["items"]) == 5
    first = body["items"][0]
    required = {
        "slug", "name", "category", "level", "batch", "code", "region", "city",
        "protectionUnit", "summary", "tags", "accent", "sourceName", "sourceUrl",
        "verifiedAt", "geoPrecision",
    }
    assert required <= set(first)
    assert first["sourceUrl"].startswith("https://www.ihchina.cn/project_details/")


def test_heritage_filter_and_detail():
    resp = client.get("/api/heritage?category=传统美术&limit=50")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] > 0
    assert all(item["category"] == "传统美术" for item in body["items"])

    slug = body["items"][0]["slug"]
    detail = client.get(f"/api/heritage/{slug}")
    assert detail.status_code == 200
    assert "story" in detail.json()
    assert client.get("/api/heritage/not-a-real-slug").status_code == 404


def test_sites_contract():
    resp = client.get("/api/sites")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 12
    first = body["items"][0]
    assert {"slug", "name", "type", "city", "address", "lat", "lng", "geoPrecision", "relatedHeritage"} <= set(first)
    assert first["relatedHeritage"]


def test_ask_uses_heritage_citation():
    resp = client.post("/api/ask", json={"question": "汉绣有哪些针法？", "language": "zh"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["confidence"] > 0.2
    assert body["citations"]
    assert body["citations"][0]["sourceType"] == "heritage"
    assert body["citations"][0]["heritageId"]
    assert body["citations"][0]["sourceUrl"].startswith("https://www.ihchina.cn/")


def test_ask_uses_site_citation_for_location_question():
    resp = client.post("/api/ask", json={"question": "湖北省博物馆在哪里？", "language": "zh"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["citations"]
    assert body["citations"][0]["sourceType"] == "site"
    assert body["citations"][0]["siteId"] == "hubei-museum"


def test_ask_refuses_off_topic_question():
    resp = client.post("/api/ask", json={"question": "今天天气怎么样？", "language": "zh"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["citations"] == []
    assert body["confidence"] == 0
    assert "未检索到" in body["answer"] or "暂未检索到" in body["answer"]


def test_inheritors_contract():
    resp = client.get("/api/inheritors?limit=3")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 141
    assert body["stats"]["total"] == 141
    assert len(body["items"]) == 3
    first = body["items"][0]
    required = {
        "slug", "name", "sex", "nation", "birth", "category", "project",
        "projectNum", "batch", "region", "city", "bio", "sourceName",
        "sourceUrl", "verifiedAt", "heritageSlug",
    }
    assert required <= set(first)
    assert first["sourceUrl"].startswith("https://www.ihchina.cn/ccr_detail/")


def test_inheritors_filter_and_detail():
    resp = client.get("/api/inheritors?heritage=ich-14180")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1
    assert all(item["heritageSlug"] == "ich-14180" for item in body["items"])
    detail = client.get(f"/api/inheritors/{body['items'][0]['slug']}")
    assert detail.status_code == 200
    assert detail.json()["name"]
    assert client.get("/api/inheritors/not-real").status_code == 404


def test_heritage_detail_includes_inheritors():
    resp = client.get("/api/heritage/ich-14180")
    assert resp.status_code == 200
    records = resp.json()["inheritorRecords"]
    assert records
    assert records[0]["project"] == "汉绣"


def test_analytics_summary_contract():
    resp = client.get("/api/analytics/summary")
    assert resp.status_code == 200
    body = resp.json()
    assert body["content"]["heritage"] == 145
    assert body["content"]["inheritors"] == 141
    assert body["content"]["sites"] == 12
    assert 0 <= body["quality"]["sourcePct"] <= 1
    assert body["quality"]["sourcePct"] == 1.0
    assert body["quality"]["inheritorLinkedPct"] > 0
    assert isinstance(body["questions"]["top"], list)
    assert body["categories"]
