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

# --------------------------------------------------------------------------- 资源分发与运维
# 生产环境务必通过 .env 显式配置；未配置时后台接口关闭、签名使用进程内临时密钥。

# 允许跨域的前端来源（逗号分隔）。留空表示放开所有来源但不允许携带凭据。
CORS_ORIGINS = [o.strip() for o in (os.getenv("CORS_ORIGINS") or "").split(",") if o.strip()]

ADMIN_TOKEN = os.getenv("ADMIN_TOKEN") or ""
PACKAGE_SIGNING_KEY = os.getenv("PACKAGE_SIGNING_KEY") or ""
PACKAGE_URL_TTL = int(_num(os.getenv("PACKAGE_URL_TTL_SECONDS"), 300))
BRIDGE_SESSION_TTL = int(_num(os.getenv("BRIDGE_SESSION_TTL_SECONDS"), 1800))
BRIDGE_MAX_SESSIONS = int(_num(os.getenv("BRIDGE_MAX_SESSIONS"), 500))

ADMIN_ENABLED = bool(ADMIN_TOKEN)

# 写接口限流（单实例兜底；生产建议在网关层做全局限流）
ADMIN_RATE_LIMIT = int(_num(os.getenv("ADMIN_RATE_LIMIT"), 30))
ADMIN_RATE_WINDOW = int(_num(os.getenv("ADMIN_RATE_WINDOW_SECONDS"), 60))

if not PACKAGE_SIGNING_KEY:
    # 开发环境回退：进程内随机密钥，重启后旧签名失效（生产必须显式配置）
    import secrets as _secrets

    PACKAGE_SIGNING_KEY = _secrets.token_urlsafe(32)
    PACKAGE_SIGNING_EPHEMERAL = True
else:
    PACKAGE_SIGNING_EPHEMERAL = False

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
