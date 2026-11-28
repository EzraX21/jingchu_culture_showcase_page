"""虚幻引擎渲染接入测试。

覆盖：接入状态、流信息、服务探测，以及 /api/unreal/* 端点契约。
用本地 HTTP 服务模拟 UE Pixel Streaming 服务，验证可达/不可达两种分支。

运行：.venv/bin/python -m pytest backend/test_unreal.py -v
"""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

from . import config, main, unreal

client = TestClient(main.app)


# ---- mock UE 服务 ----


class _UEHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"ok"
        self.send_response(200)
        self.send_header("content-type", "text/plain")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # 保持测试输出干净
        pass


@pytest.fixture
def ue_server():
    """启动一个模拟 UE 流服务的本地 HTTP 服务，返回其地址。"""
    server = ThreadingHTTPServer(("127.0.0.1", 0), _UEHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    yield f"http://127.0.0.1:{port}"
    server.shutdown()
    server.server_close()


def _set_ue(monkeypatch, url: str) -> None:
    """把 UE 配置指向指定地址并标记为已配置。"""
    monkeypatch.setitem(config.UE, "stream_url", url)
    monkeypatch.setattr(config, "UE_CONFIGURED", True)


# ---- 纯函数 ----


def test_ue_status_not_configured(monkeypatch):
    monkeypatch.setattr(config, "UE_CONFIGURED", False)
    status = unreal.ue_status()
    assert status["configured"] is False
    assert status["baseUrl"] is None
    assert status["streamName"] is None


def test_ue_status_configured(monkeypatch, ue_server):
    _set_ue(monkeypatch, ue_server)
    status = unreal.ue_status()
    assert status["configured"] is True
    assert status["baseUrl"] == ue_server
    assert status["streamName"]


def test_stream_info_fallback_when_not_configured(monkeypatch):
    monkeypatch.setattr(config, "UE_CONFIGURED", False)
    info = unreal.stream_info()
    assert info["engine"] == "unreal"
    assert info["configured"] is False
    assert info["reachable"] is False
    assert info["renderMode"] == "fallback"
    assert info["signalingUrl"] is None


def test_stream_info_unreal_when_reachable(monkeypatch, ue_server):
    _set_ue(monkeypatch, ue_server)
    info = unreal.stream_info()
    assert info["configured"] is True
    assert info["reachable"] is True
    assert info["renderMode"] == "unreal"
    assert info["signalingUrl"] == ue_server


def test_stream_info_fallback_when_unreachable(monkeypatch):
    # 指向一个连接被拒的地址，模拟 UE 服务不可达
    _set_ue(monkeypatch, "http://127.0.0.1:1")
    info = unreal.stream_info()
    assert info["configured"] is True
    assert info["reachable"] is False
    assert info["renderMode"] == "fallback"


def test_probe_ue_reachable(monkeypatch, ue_server):
    _set_ue(monkeypatch, ue_server)
    assert unreal.probe_ue() is True


def test_probe_ue_unreachable(monkeypatch):
    _set_ue(monkeypatch, "http://127.0.0.1:1")
    assert unreal.probe_ue() is False


def test_probe_ue_not_configured(monkeypatch):
    monkeypatch.setattr(config, "UE_CONFIGURED", False)
    assert unreal.probe_ue() is False


# ---- 端点契约 ----


def test_unreal_stream_endpoint_fallback(monkeypatch):
    monkeypatch.setattr(config, "UE_CONFIGURED", False)
    resp = client.get("/api/unreal/stream")
    assert resp.status_code == 200
    body = resp.json()
    assert {"engine", "configured", "reachable", "renderMode", "signalingUrl", "streamName"} <= set(body)
    assert body["renderMode"] == "fallback"


def test_unreal_stream_endpoint_unreal(monkeypatch, ue_server):
    _set_ue(monkeypatch, ue_server)
    resp = client.get("/api/unreal/stream")
    assert resp.status_code == 200
    body = resp.json()
    assert body["renderMode"] == "unreal"
    assert body["signalingUrl"] == ue_server


def test_unreal_status_endpoint(monkeypatch, ue_server):
    _set_ue(monkeypatch, ue_server)
    resp = client.get("/api/unreal/status")
    assert resp.status_code == 200
    body = resp.json()
    assert body["configured"] is True
    assert body["reachable"] is True
    assert body["baseUrl"] == ue_server


def test_health_includes_ue(monkeypatch, ue_server):
    _set_ue(monkeypatch, ue_server)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert "ue" in body
    assert body["ue"]["configured"] is True
    assert body["ue"]["baseUrl"] == ue_server
