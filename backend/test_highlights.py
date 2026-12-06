"""四大亮点能力测试：声学实验室 / 文化基因图谱 / AI 策展 / 学术引用。"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from . import main


@pytest.fixture(scope="module")
def client():
    return TestClient(main.app)


# ---------------------------------------------------------------- 声学实验室


def test_bells_dataset(client):
    data = client.get("/api/acoustics/bells").json()
    inst = data["instrument"]
    assert inst["totalBells"] == 65
    assert inst["layers"] == 3 and inst["groups"] == 8
    assert inst["heldBy"] == "湖北省博物馆"
    assert len(data["bells"]) >= 8
    assert len(data["twelveLu"]) == 12
    assert data["sources"]


def test_each_bell_has_two_tones_a_third_apart(client):
    bells = client.get("/api/acoustics/bells").json()["bells"]
    for bell in bells:
        center, side = bell["center"]["hz"], bell["side"]["hz"]
        assert side > center
        cents = 1200 * __import__("math").log2(side / center)
        # 正鼓音与侧鼓音应落在三度区间（约 300 或 400 音分）
        assert 280 <= cents <= 420, f"{bell['name']} 音程 {cents:.0f} 音分"


def test_bell_range_matches_literature(client):
    bells = client.get("/api/acoustics/bells").json()["bells"]
    low = min(b["center"]["hz"] for b in bells)
    high = max(b["center"]["hz"] for b in bells)
    assert low == pytest.approx(64.8, abs=0.5)      # 文献：最低 C2 64.8 Hz
    assert high == pytest.approx(2329.1, abs=0.5)   # 文献：最高 D7 2329.1 Hz


# ---------------------------------------------------------------- 文化基因图谱


def test_graph_has_all_node_types(client):
    data = client.get("/api/graph?limit=60").json()
    types = {node["type"] for node in data["nodes"]}
    assert {"heritage", "inheritor", "category", "city"} <= types
    assert data["stats"]["nodes"] == len(data["nodes"])
    assert data["stats"]["edges"] == len(data["edges"])


def test_graph_edges_are_well_formed(client):
    data = client.get("/api/graph?limit=40").json()
    ids = {node["id"] for node in data["nodes"]}
    for edge in data["edges"]:
        assert edge["source"] in ids and edge["target"] in ids
        assert edge["type"] in {"belongs", "located", "inherits"}


def test_graph_category_filter(client):
    data = client.get("/api/graph?category=传统技艺&limit=40").json()
    assert data["category"] == "传统技艺"
    heritage = [n for n in data["nodes"] if n["type"] == "heritage"]
    assert heritage
    assert all(n["category"] == "传统技艺" for n in heritage)


def test_graph_limit_enforced(client):
    data = client.get("/api/graph?limit=10").json()
    assert data["stats"]["heritage"] <= 10


# ---------------------------------------------------------------- AI 策展


def test_curator_plan_respects_budget(client):
    plan = client.post("/api/curator/plan", json={"minutes": 60}).json()
    assert plan["stops"]
    assert plan["totalMinutes"] <= 60
    assert sum(stop["minutes"] for stop in plan["stops"]) == plan["totalMinutes"]
    for stop in plan["stops"]:
        assert stop["order"] >= 1
        assert stop["minutes"] >= 6


def test_curator_plan_matches_interests(client):
    plan = client.post(
        "/api/curator/plan",
        json={"minutes": 120, "interests": ["传统技艺"], "language": "zh"},
    ).json()
    exhibit_stops = [s for s in plan["stops"] if s["kind"] == "exhibit"]
    assert exhibit_stops
    assert all(s["category"] == "传统技艺" for s in exhibit_stops)


def test_curator_plan_bilingual(client):
    zh = client.post("/api/curator/plan", json={"minutes": 60, "language": "zh"}).json()
    en = client.post("/api/curator/plan", json={"minutes": 60, "language": "en"}).json()
    assert zh["summary"] != en["summary"]


def test_curator_plan_rejects_bad_budget(client):
    assert client.post("/api/curator/plan", json={"minutes": 5}).status_code == 422
    assert client.post("/api/curator/plan", json={"minutes": 999}).status_code == 422


# ---------------------------------------------------------------- 学术引用


@pytest.mark.parametrize("style", ["apa", "chicago", "bibtex", "ris"])
def test_citation_styles(client, style):
    data = client.get(f"/api/heritage/ich-14180/citation?style={style}").json()
    assert data["style"] == style
    assert "汉绣" in data["text"]
    assert data["sourceUrl"]
    assert data["accessedAt"]


def test_citation_unknown_style_falls_back(client):
    data = client.get("/api/heritage/ich-14180/citation?style=harvard").json()
    assert data["style"] == "apa"


def test_citation_unknown_item(client):
    assert client.get("/api/heritage/nope/citation").status_code == 404


def test_bibtex_is_valid_shape(client):
    text = client.get("/api/heritage/ich-23564/citation?style=bibtex").json()["text"]
    assert text.startswith("@misc{")
    assert text.rstrip().endswith("}")
    assert "title = {" in text
