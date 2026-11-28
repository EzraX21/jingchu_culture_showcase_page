"""后端配置：读取根目录 .env，数据统一存放在根目录 data/。"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_env(path: Path) -> None:
    if not path.exists():
        return
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env(ROOT / ".env")


def _num(value: str | None, fallback: float) -> float:
    try:
        return float(value) if value not in (None, "") else fallback
    except ValueError:
        return fallback


DATA_DIR = ROOT / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
TMP_DIR = DATA_DIR / "tmp"
DB_PATH = DATA_DIR / "heritage.db"

PORT = int(_num(os.getenv("PORT"), 8000))
UPLOAD_MAX_MB = _num(os.getenv("UPLOAD_MAX_MB"), 25)
VIDEO_MAX_MB = _num(os.getenv("VIDEO_MAX_MB"), 200)

LLM = {
    "base_url": (os.getenv("LLM_BASE_URL") or "").rstrip("/"),
    "api_key": os.getenv("LLM_API_KEY") or "",
    "model": os.getenv("LLM_MODEL") or "gpt-4o-mini",
    "timeout": _num(os.getenv("LLM_TIMEOUT_MS"), 60000) / 1000,
}

ASR = {
    "base_url": (os.getenv("ASR_BASE_URL") or "").rstrip("/"),
    "api_key": os.getenv("ASR_API_KEY") or "",
    "model": os.getenv("ASR_MODEL") or "whisper-1",
    "language": os.getenv("ASR_LANGUAGE") or "",
    "timeout": _num(os.getenv("ASR_TIMEOUT_MS"), 300000) / 1000,
}

LLM_CONFIGURED = bool(LLM["base_url"] and LLM["api_key"])
ASR_CONFIGURED = bool(ASR["base_url"] and ASR["api_key"])

# 虚幻引擎（Unreal Engine）渲染接入
# UE 通过 Pixel Streaming 以服务形式运行，将 3D 场景渲染为流推送到浏览器。
# 后端读取流服务配置、探测存活、向前端提供接入信息，使前端可切换为虚幻引擎渲染。
UE = {
    "stream_url": (os.getenv("UE_STREAM_URL") or "").rstrip("/"),
    "stream_name": os.getenv("UE_STREAM_NAME") or "heritage-museum",
    "app_path": os.getenv("UE_APP_PATH") or "",
    "api_key": os.getenv("UE_API_KEY") or "",
    "timeout": _num(os.getenv("UE_TIMEOUT_MS"), 30000) / 1000,
}

UE_CONFIGURED = bool(UE["stream_url"])

ALLOWED_EXTENSIONS = {
    ".docx",
    ".doc",
    ".pdf",
    ".xlsx",
    ".xls",
    ".csv",
    ".html",
    ".htm",
    ".txt",
    ".md",
}
VIDEO_EXTENSIONS = {".mp4"}

DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
TMP_DIR.mkdir(parents=True, exist_ok=True)
