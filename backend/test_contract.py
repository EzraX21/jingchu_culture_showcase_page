"""前端接口契约测试。

目的：钉死 src/api.ts 中声明的每个端点的响应结构，保证后端改动不会
悄悄删除字段、改名或改类型，从而破坏前端调用。

运行：.venv/bin/python -m pytest backend/test_contract.py -v
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from . import db, main

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def _isolate_ask_history():
    """每个契约测试结束后清空问答记录，避免测试写入污染真实库。"""
    yield
    with db._lock, db.conn:
        db.conn.execute("DELETE FROM ask_logs")

# ---- 前端 api.ts 声明的必需字段（不可删、不可改名）----

HEALTH_REQUIRED = {"ok", "database", "llm", "asr", "queue", "stats"}
STATUS_REQUIRED = {"configured", "baseUrl", "model"}
STATS_REQUIRED = {"materials", "characters", "chunks", "pending", "questions", "byType"}

MATERIAL_SUMMARY_REQUIRED = {
    "id", "title", "source_type", "source_name", "size", "char_count",
    "chunk_count", "summary", "keywords", "category", "status",
    "enrich_mode", "error", "created_at",
}

CITATION_REQUIRED = {"index", "materialId", "chunkIndex", "title", "startSec", "snippet"}
ASK_REQUIRED = {"question", "answer", "mode", "citations", "matchedChunks", "elapsedMs"}
CHAPTER_REQUIRED = {"id", "material_id", "idx", "start_sec", "end_sec", "title", "summary", "points", "text"}
HISTORY_ITEM_REQUIRED = {"id", "question", "answer", "mode", "created_at"}

# 足够长、能切出有效 chunk（>20 字）的样例正文
TEXT_SAMPLE = (
    "荆楚非遗承载着长江中游数千年的文化记忆。从曾侯乙编钟的双音结构，到楚式漆器的朱黑配色，"
    "从越王勾践剑的锻造工艺，到汉绣的针法传承，每一项技艺都凝结着匠人对时间与材料的理解。"
    "数字技术让这些器物以新的方式被看见：三维建模还原形制，语音讲解传递文化语境，"
    "知识库把分散的工艺资料整理成可检索、可引用的结构，为研究者与学习者提供入口。"
    "传承不是静止的保存，而是在理解中不断生长。"
)


def _upload_text() -> int:
    resp = client.post(
        "/api/materials",
        files={"files": ("contract_sample.txt", TEXT_SAMPLE.encode("utf-8"), "text/plain")},
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["failed"] == 0, body
    return body["items"][0]["id"]


@pytest.fixture
def material_id():
    mid = _upload_text()
    yield mid
    client.delete(f"/api/materials/{mid}")


# ---------------------------------------------------------------- 系统

def test_health_contract():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert HEALTH_REQUIRED <= set(body)
    assert STATUS_REQUIRED <= set(body["llm"])
    assert STATUS_REQUIRED <= set(body["asr"])
    assert STATS_REQUIRED <= set(body["stats"])
    assert isinstance(body["llm"]["configured"], bool)


# ---------------------------------------------------------------- 资料

def test_upload_contract():
    resp = client.post(
        "/api/materials",
        files={"files": ("c.txt", TEXT_SAMPLE.encode("utf-8"), "text/plain")},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert {"items", "failed", "extractMode"} <= set(body)
    assert isinstance(body["items"], list)
    mid = body["items"][0]["id"]
    client.delete(f"/api/materials/{mid}")


def test_list_materials_contract():
    resp = client.get("/api/materials?limit=5&offset=0")
    assert resp.status_code == 200
    body = resp.json()
    assert {"total", "items", "limit", "offset"} <= set(body)
    assert body["limit"] == 5 and body["offset"] == 0
    for item in body["items"]:
        assert MATERIAL_SUMMARY_REQUIRED <= set(item)


def test_material_detail_contract(material_id: int):
    resp = client.get(f"/api/materials/{material_id}")
    assert resp.status_code == 200
    body = resp.json()
    assert MATERIAL_SUMMARY_REQUIRED <= set(body)


def test_material_detail_with_chunks_contract(material_id: int):
    resp = client.get(f"/api/materials/{material_id}?chunks=1")
    assert resp.status_code == 200
    body = resp.json()
    assert MATERIAL_SUMMARY_REQUIRED <= set(body)
    assert body["chunks"] is not None
    for chunk in body["chunks"]:
        assert {"id", "idx", "text", "char_count", "start_sec"} <= set(chunk)


def test_enrich_contract(material_id: int):
    # 契约修复点：响应必须含前端声明的 id 与 status
    resp = client.post(f"/api/materials/{material_id}/enrich")
    assert resp.status_code == 202
    body = resp.json()
    assert {"id", "status"} <= set(body)
    assert body["id"] == material_id


def test_delete_contract(material_id: int):
    # 契约修复点：响应必须含前端声明的 ok
    resp = client.delete(f"/api/materials/{material_id}")
    assert resp.status_code == 200
    body = resp.json()
    assert "ok" in body
    assert body["ok"] is True
    # 已删除，再次删除应 404
    assert client.delete(f"/api/materials/{material_id}").status_code == 404


def test_import_url_contract(monkeypatch):
    def fake_parse_url(url: str):  # 同步签名，与真实 parse_url 一致，run_in_threadpool 调用
        return {"type": "url", "sourceName": url, "title": "契约测试网页", "text": TEXT_SAMPLE}

    monkeypatch.setattr(main.parsers, "parse_url", fake_parse_url)
    resp = client.post("/api/materials/url", json={"url": "https://example.com/contract"})
    assert resp.status_code == 201
    body = resp.json()
    assert {"id", "title", "chunks"} <= set(body)
    client.delete(f"/api/materials/{body['id']}")


# ---------------------------------------------------------------- 章节

def test_chapters_contract(material_id: int):
    resp = client.get(f"/api/materials/{material_id}/chapters")
    assert resp.status_code == 200
    body = resp.json()
    assert {"materialId", "title", "durationSec", "total", "items"} <= set(body)
    assert body["materialId"] == material_id
    for chapter in body["items"]:
        assert CHAPTER_REQUIRED <= set(chapter)


def test_chapter_archive_contract():
    resp = client.get("/api/chapters?limit=10&offset=0")
    assert resp.status_code == 200
    body = resp.json()
    assert {"total", "items", "limit", "offset"} <= set(body)
    for chapter in body["items"]:
        assert CHAPTER_REQUIRED <= set(chapter)


# ---------------------------------------------------------------- 问答

def test_ask_contract(material_id: int):
    resp = client.post("/api/ask", json={"question": "荆楚非遗有哪些代表性技艺？", "language": "zh"})
    assert resp.status_code == 200
    body = resp.json()
    assert ASK_REQUIRED <= set(body)
    assert body["question"] == "荆楚非遗有哪些代表性技艺？"
    assert body["mode"] in {"agent", "local"}
    for citation in body["citations"]:
        assert CITATION_REQUIRED <= set(citation)


def test_ask_history_contract(material_id: int):
    client.post("/api/ask", json={"question": "编钟为什么能一钟双音？", "language": "zh"})
    resp = client.get("/api/ask/history?limit=5")
    assert resp.status_code == 200
    body = resp.json()
    assert {"items"} <= set(body)
    assert isinstance(body["items"], list) and body["items"], "应有至少一条问答记录"
    for item in body["items"]:
        assert HISTORY_ITEM_REQUIRED <= set(item)
