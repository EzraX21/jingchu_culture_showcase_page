"""荆楚非遗 AI 文化旅游平台 · FastAPI 后端。

启动：python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
接口面板：http://localhost:8000/docs
"""

from __future__ import annotations

import hashlib
import hmac
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal

from fastapi import Depends, FastAPI, File, Header, Query, Request, Response, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import (acoustics, agent, analytics, bridge, citation, config, curator, db, graph,
               halls, heritage, llm, parsers, ratelimit, retrieval, unreal, video)


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def require_admin(authorization: str | None = Header(default=None, alias="Authorization")) -> str:
    """后台运维鉴权：Authorization: Bearer <ADMIN_TOKEN>。

    使用常数时间比较避免计时攻击；未配置 ADMIN_TOKEN 时接口整体关闭。
    """
    if not config.ADMIN_ENABLED:
        raise ApiError(503, "ADMIN_DISABLED", "未配置 ADMIN_TOKEN，资源更新接口未启用")
    token = ""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    if not token or not hmac.compare_digest(token, config.ADMIN_TOKEN):
        raise ApiError(401, "UNAUTHORIZED", "管理令牌无效")
    return "admin"


def admin_rate_guard(request: Request) -> None:
    """写接口限流：按客户端 IP 计数，超限返回 429。"""
    client = request.client.host if request.client else "unknown"
    if not ratelimit.allow(f"admin:{client}", limit=config.ADMIN_RATE_LIMIT, window_seconds=config.ADMIN_RATE_WINDOW):
        raise ApiError(429, "RATE_LIMITED", "请求过于频繁，请稍后再试")


@asynccontextmanager
async def lifespan(_: FastAPI):
    agent.start_workers()
    video.start_workers()
    pending = db.ids_by_status("pending")
    for material_id in pending:
        agent.enqueue_enrichment(material_id)
    if pending:
        print(f"[api] 重新排队 {len(pending)} 个待抽取资料")
    extracting = db.ids_by_status("extracting")
    for material_id in extracting:
        video.enqueue_video(material_id)
    if extracting:
        print(f"[api] 重新排队 {len(extracting)} 个待转写视频")
    yield


heritage.ensure_seed()
halls.ensure_seed()


TAGS_METADATA = [
    {"name": "系统", "description": "健康检查与统计信息"},
    {"name": "展厅", "description": "UE 展厅资源清单、分包、点位与游览模式"},
    {"name": "名录", "description": "荆楚国家级非遗名录、详情与官方来源"},
    {"name": "传承人", "description": "国家级非遗代表性项目代表性传承人"},
    {"name": "运营", "description": "内容完整度、问答质量与内容缺口（只读）"},
    {"name": "地图", "description": "博物馆 / 传习所 / 景区文化坐标"},
    {"name": "资料", "description": "Word / Excel / PDF / 网页 / MP4 资料的上传、查询与删除"},
    {"name": "章节", "description": "视频自动切分出的章节与知识点"},
    {"name": "问答", "description": "基于已入库资料的检索增强问答"},
]

app = FastAPI(
    title="荆楚非遗 AI 文化旅游平台 API",
    version="2.0.0",
    description=(
        "真实可用的非遗资料后端：支持 Word、Excel、PDF、网页与 MP4 视频入库，"
        "自动抽取摘要、关键词与分类；视频会自动转写并切分章节；"
        "问答接口返回带来源引用的答案。\n\n"
        "**配置**：在根目录 `.env` 中填写 `LLM_API_KEY` 启用智能体，"
        "填写 `ASR_API_KEY` 启用视频语音转写。未配置时自动回退本地检索。"
    ),
    docs_url=None,  # 使用自定义文档页（锁定 swagger-ui v4，才能渲染文件上传控件）
    redoc_url=None,
    openapi_url="/openapi.json",
    openapi_tags=TAGS_METADATA,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    # 最佳实践：* 与 credentials 不能同时开（浏览器会拒绝）。
    # 未配置 CORS_ORIGINS 时放开来源但不带凭据；配置后用白名单并允许凭据。
    allow_origins=config.CORS_ORIGINS or ["*"],
    allow_credentials=bool(config.CORS_ORIGINS),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def access_log_middleware(request: Request, call_next):
    """结构化访问日志 + 请求 ID，便于排障与链路追踪。"""
    import json as _json
    import time as _time
    import uuid as _uuid

    request_id = request.headers.get("x-request-id") or _uuid.uuid4().hex[:16]
    started = _time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((_time.perf_counter() - started) * 1000, 1)
    response.headers["X-Request-ID"] = request_id
    record = {
        "ts": _time.strftime("%Y-%m-%dT%H:%M:%SZ", _time.gmtime()),
        "requestId": request_id,
        "method": request.method,
        "path": request.url.path,
        "status": response.status_code,
        "ms": elapsed_ms,
    }
    print("[access] " + _json.dumps(record, ensure_ascii=False), flush=True)
    return response


def _fix_binary_uploads(schema: dict[str, Any]) -> dict[str, Any]:
    """把 contentMediaType 形式的二进制字段改写为 format: binary。

    新版 Pydantic 会为 UploadFile 生成 contentMediaType: application/octet-stream，
    Swagger UI 不会为它渲染文件选择按钮，改写后即可正常显示。
    """
    for component in (schema.get("components", {}).get("schemas", {}) or {}).values():
        if not isinstance(component, dict):
            continue
        for prop in (component.get("properties", {}) or {}).values():
            if not isinstance(prop, dict):
                continue
            candidates = [prop]
            items = prop.get("items")
            if isinstance(items, dict):
                candidates.append(items)
            for candidate in candidates:
                if candidate.get("contentMediaType") == "application/octet-stream":
                    candidate.pop("contentMediaType", None)
                    candidate["format"] = "binary"
    return schema


_original_openapi = app.openapi


def custom_openapi() -> dict[str, Any]:
    if not app.openapi_schema:
        from fastapi.openapi.utils import get_openapi

        # 用 OpenAPI 3.0 生成：Swagger UI 才能正确渲染 array of binary 文件上传控件
        schema = get_openapi(
            title=app.title,
            version=app.version,
            openapi_version="3.0.2",
            summary=getattr(app, "summary", None),
            description=app.description,
            routes=app.routes,
            tags=app.openapi_tags,
            servers=app.servers,
        )
        app.openapi_schema = _fix_binary_uploads(schema)
    return app.openapi_schema


app.openapi = custom_openapi


# ---------------------------------------------------------------- 数据模型


class LlmStatus(BaseModel):
    configured: bool = Field(description="是否已配置")
    baseUrl: str | None = Field(default=None, description="接口地址")
    model: str | None = Field(default=None, description="模型名称")


class Stats(BaseModel):
    materials: int = Field(description="资料总数")
    characters: int = Field(description="总字数")
    chunks: int = Field(description="检索块数")
    chapters: int = Field(default=0, description="章节数")
    heritage: int = Field(default=0, description="非遗名录项目数")
    sites: int = Field(default=0, description="文化地图坐标数")
    inheritors: int = Field(default=0, description="代表性传承人数")
    pending: int = Field(description="处理中的任务数")
    questions: int = Field(description="累计提问数")
    byType: list[dict[str, Any]] = Field(default_factory=list, description="按资料类型统计")


class HealthResponse(BaseModel):
    ok: bool
    service: str
    database: str
    llm: LlmStatus
    asr: LlmStatus
    ue: UeStatus
    queue: int = Field(description="智能体抽取队列")
    videoQueue: int = Field(description="视频处理队列")
    stats: Stats
    time: str


class MaterialSummary(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: int
    title: str
    source_type: str
    source_name: str
    size: int = 0
    char_count: int = 0
    chunk_count: int = 0
    duration_sec: float | None = None
    chapter_count: int = 0
    summary: str | None = None
    keywords: list[str] = Field(default_factory=list)
    category: str | None = None
    status: str = Field(description="extracting / pending / ready / error")
    enrich_mode: str | None = None
    error: str | None = None
    created_at: str


class MaterialDetail(MaterialSummary):
    stored_path: str | None = None
    sha256: str | None = None
    lang: str | None = None
    updated_at: str | None = None
    chunks: list[dict[str, Any]] | None = None
    chapters: list[dict[str, Any]] | None = None


class MaterialListResponse(BaseModel):
    total: int
    items: list[MaterialSummary]
    limit: int
    offset: int


class UploadItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: int | None = None
    file: str | None = None
    title: str | None = None
    type: str | None = None
    characters: int | None = None
    chunks: int | None = None
    status: str | None = None
    queued: bool | None = None
    skipped: bool | None = None
    reason: str | None = None
    error: str | None = None


class UploadResponse(BaseModel):
    items: list[UploadItem]
    failed: int
    extractMode: Literal["agent", "local"]
    asrConfigured: bool


class UrlImportRequest(BaseModel):
    url: str = Field(description="要抓取的网页地址（http/https）", examples=["https://example.com/article"])


class UrlImportResponse(BaseModel):
    id: int
    title: str
    url: str
    characters: int
    chunks: int
    status: str


# ---------------------------------------------------------------- UE 展厅 / 桥协议模型


class HallPackage(BaseModel):
    quality: Literal["low", "medium", "high"]
    qualityLabel: dict[str, str] = Field(default_factory=dict)
    url: str
    sizeMb: int
    hash: str = ""
    features: list[str] = Field(default_factory=list)
    minDeviceScore: int = 0
    version: str = ""


class HallExhibit(BaseModel):
    slug: str
    name: dict[str, str] = Field(default_factory=dict)
    heritageSlug: str | None = None
    virtual: dict[str, Any] = Field(default_factory=dict)
    physical: dict[str, Any] = Field(default_factory=dict)
    anchorId: str = ""


class HallTour(BaseModel):
    mode: Literal["free", "spirit", "auto", "scholar"]
    name: dict[str, str] = Field(default_factory=dict)
    waypoints: list[str] = Field(default_factory=list)
    narration: list[dict[str, Any]] = Field(default_factory=list)


class HallSummary(BaseModel):
    slug: str
    name: dict[str, str] = Field(default_factory=dict)
    summary: dict[str, str] = Field(default_factory=dict)
    category: str | None = None
    levelName: str
    siteSlug: str | None = None
    city: str | None = None
    mapAnchor: dict[str, Any] = Field(default_factory=dict)
    heroExhibit: str | None = None
    seedVersion: str = ""


class HallDetail(HallSummary):
    packages: list[HallPackage] = Field(default_factory=list)
    exhibits: list[HallExhibit] = Field(default_factory=list)
    tours: list[HallTour] = Field(default_factory=list)
    totalSizeMb: int = 0


class HallListResponse(BaseModel):
    total: int
    items: list[HallSummary]


class SessionConfigResponse(BaseModel):
    protocol: str
    sessionId: str
    hallSlug: str
    levelName: str
    language: str
    quality: str
    package: dict[str, Any] | None = None
    mode: str
    tour: HallTour | None = None
    anchors: list[dict[str, Any]] = Field(default_factory=list)
    issuedAt: str


class UeEventRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    type: str = Field(description="事件类型：exhibit.clicked / position / mode.changed / ready / heartbeat")
    hallSlug: str | None = None
    anchorId: str | None = None
    language: Literal["zh", "en", "ja", "ko", "de"] = "zh"


class CuratorPlanRequest(BaseModel):
    minutes: int = Field(default=120, ge=30, le=480, description="可用参观时长（分钟）")
    interests: list[str] = Field(default_factory=list, description="兴趣门类，如 传统技艺、传统戏剧")
    city: str = Field(default="", description="限定城市，用于补充文化坐标")
    language: Literal["zh", "en", "ja", "ko", "de"] = "zh"
    includeSites: bool = Field(default=True, description="是否加入文化坐标站点")


class PackagePublishRequest(BaseModel):
    url: str = Field(min_length=8, description="资源包 http(s) 地址")
    sizeMb: int = Field(gt=0, description="资源包体积（MB）")
    hash: str = Field(min_length=8, description="校验值，如 sha256:...")
    version: str | None = Field(default=None, description="版本号；留空自动 +1")
    note: str = Field(default="", description="更新说明，写入审计")


class BridgeCreateRequest(BaseModel):
    hallSlug: str = Field(min_length=1, description="展厅 slug")
    language: Literal["zh", "en", "ja", "ko", "de"] = "zh"
    quality: Literal["low", "medium", "high"] | None = None
    deviceScore: int = Field(default=100, ge=0, le=100)
    mode: Literal["free", "spirit", "auto", "scholar"] = "free"


class BridgeCommandRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    type: str = Field(description="set.language / set.mode / set.quality / focus.exhibit / spirit.toggle")
    payload: dict[str, Any] = Field(default_factory=dict)



class UeStatus(BaseModel):
    configured: bool = Field(description="是否已配置虚幻引擎渲染接入")
    baseUrl: str | None = Field(default=None, description="UE 流服务地址")
    streamName: str | None = Field(default=None, description="UE 流名称")
    reachable: bool | None = Field(
        default=None, description="UE 流服务是否可达（health 不做探测，故为 null）"
    )


class StreamInfoResponse(BaseModel):
    engine: str
    configured: bool
    reachable: bool
    renderMode: Literal["unreal", "fallback"]
    signalingUrl: str | None = None
    streamName: str | None = None
    appPath: str | None = None


class Chapter(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: int
    material_id: int
    idx: int
    start_sec: float = Field(description="章节开始秒数")
    end_sec: float = Field(description="章节结束秒数")
    title: str | None = None
    summary: str | None = None
    points: list[str] = Field(default_factory=list, description="知识点")
    text: str


class ChapterListResponse(BaseModel):
    materialId: int
    title: str
    durationSec: float | None = None
    total: int
    items: list[Chapter]


class ChapterArchiveResponse(BaseModel):
    total: int
    items: list[Chapter]
    limit: int
    offset: int


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500, examples=["编钟为什么能一钟双音？"])
    language: Literal["zh", "en", "ja", "ko", "de"] = Field(default="zh", description="回答语言")
    materialIds: list[int] = Field(default_factory=list, description="限定资料 ID，留空表示全部")
    topK: int = Field(default=6, ge=1, le=12, description="参与回答的资料片段数量")


class Citation(BaseModel):
    index: int
    materialId: int = 0
    chunkIndex: int = 0
    title: str
    startSec: float | None = None
    snippet: str
    sourceType: Literal["material", "heritage", "site"] = "material"
    heritageId: str | None = None
    siteId: str | None = None
    sourceUrl: str | None = None
    region: str | None = None


class AskResponse(BaseModel):
    question: str
    answer: str
    mode: Literal["agent", "local"]
    citations: list[Citation]
    matchedChunks: int
    confidence: float = 0.0
    elapsedMs: int
    notice: str | None = None


class HeritageSummary(BaseModel):
    model_config = ConfigDict(extra="allow")

    slug: str
    name: str
    nameEn: str = ""
    category: str
    level: str
    batch: str
    code: str
    region: str
    city: str
    protectionUnit: str = ""
    summary: str
    tags: list[str] = Field(default_factory=list)
    accent: str = "#78dfc2"
    sourceName: str = ""
    sourceUrl: str = ""
    verifiedAt: str = ""
    lat: float | None = None
    lng: float | None = None
    geoPrecision: str = "city"
    inheritors: list[str] = Field(default_factory=list)


class HeritageFacet(BaseModel):
    name: str
    count: int


class InheritorSummary(BaseModel):
    model_config = ConfigDict(extra="allow")

    slug: str
    name: str
    sex: str = ""
    nation: str = ""
    birth: str = ""
    category: str
    project: str
    projectNum: str = ""
    batch: str = ""
    region: str = ""
    city: str = ""
    bio: str = ""
    sourceName: str = ""
    sourceUrl: str = ""
    verifiedAt: str = ""
    heritageSlug: str | None = None


class InheritorFacets(BaseModel):
    categories: list[HeritageFacet] = Field(default_factory=list)
    cities: list[HeritageFacet] = Field(default_factory=list)


class InheritorStats(BaseModel):
    total: int
    categories: int
    cities: int


class InheritorListResponse(BaseModel):
    total: int
    items: list[InheritorSummary]
    limit: int
    offset: int
    facets: InheritorFacets
    stats: InheritorStats


class HeritageDetail(HeritageSummary):
    story: str = ""
    inheritorRecords: list[InheritorSummary] = Field(default_factory=list)


class HeritageFacets(BaseModel):
    categories: list[HeritageFacet] = Field(default_factory=list)
    regions: list[HeritageFacet] = Field(default_factory=list)
    batches: list[HeritageFacet] = Field(default_factory=list)
    cities: list[HeritageFacet] = Field(default_factory=list)


class HeritageStats(BaseModel):
    total: int
    categories: int
    regions: int
    cities: int


class HeritageListResponse(BaseModel):
    total: int
    items: list[HeritageSummary]
    limit: int
    offset: int
    facets: HeritageFacets
    stats: HeritageStats


class SiteRelated(BaseModel):
    slug: str
    name: str


class SiteSummary(BaseModel):
    model_config = ConfigDict(extra="allow")

    slug: str
    name: str
    type: str
    city: str
    address: str = ""
    lat: float | None = None
    lng: float | None = None
    geoPrecision: str = "approx"
    description: str = ""
    tags: list[str] = Field(default_factory=list)
    sourceName: str = ""
    verifiedAt: str = ""
    relatedHeritage: list[SiteRelated] = Field(default_factory=list)


class SiteListResponse(BaseModel):
    total: int
    items: list[SiteSummary]
    cities: list[HeritageFacet]


# ---------------------------------------------------------------- 辅助函数


def _ingest_file(filename: str, data: bytes, mime: str) -> dict[str, Any]:
    safe_name = Path(filename or "upload").name or "upload"
    extension = Path(safe_name).suffix.lower()
    is_video = extension in config.VIDEO_EXTENSIONS
    if not is_video and extension not in config.ALLOWED_EXTENSIONS:
        raise ApiError(
            415,
            "UNSUPPORTED_TYPE",
            f"不支持的文件类型 {extension or '（无扩展名）'}，支持："
            + "、".join(sorted(config.ALLOWED_EXTENSIONS | config.VIDEO_EXTENSIONS)),
        )

    limit_mb = config.VIDEO_MAX_MB if is_video else config.UPLOAD_MAX_MB
    if len(data) > limit_mb * 1024 * 1024:
        raise ApiError(
            413,
            "FILE_TOO_LARGE",
            f"文件超过 {int(limit_mb)} MB 上限（视频 {int(config.VIDEO_MAX_MB)} MB / 文档 {int(config.UPLOAD_MAX_MB)} MB）",
        )

    digest = hashlib.sha256(data).hexdigest()
    duplicate = db.find_material_by_hash(digest)
    if duplicate:
        return {
            "skipped": True,
            "reason": "duplicate",
            "id": duplicate["id"],
            "title": duplicate["title"],
            "file": safe_name,
        }

    stored_path = config.UPLOAD_DIR / f"{int(time.time() * 1000)}-{digest[:8]}{extension}"
    stored_path.write_bytes(data)

    if is_video:
        title = Path(safe_name).stem.strip() or "未命名视频"
        material_id = db.insert_material(
            title=title,
            source_type="video",
            source_name=safe_name,
            stored_path=str(stored_path),
            sha256=digest,
            size=len(data),
            char_count=0,
            chunk_count=0,
            status="extracting",
        )
        video.enqueue_video(material_id)
        return {
            "id": material_id,
            "file": safe_name,
            "title": title,
            "type": "video",
            "characters": 0,
            "chunks": 0,
            "status": "extracting",
            "queued": True,
        }

    parsed = parsers.parse_buffer(data, safe_name, mime)
    if not parsed["text"].strip():
        stored_path.unlink(missing_ok=True)
        raise ApiError(422, "EMPTY_CONTENT", "未能抽取到正文，可能是扫描版 PDF 或空文件")
    chunks = parsers.chunk_text(parsed["text"])
    if not chunks:
        stored_path.unlink(missing_ok=True)
        raise ApiError(422, "EMPTY_CONTENT", "正文过短，未能形成有效资料块")

    material_id = db.insert_material(
        title=parsed["title"] or Path(safe_name).stem,
        source_type=parsed["type"],
        source_name=safe_name,
        stored_path=str(stored_path),
        sha256=digest,
        size=len(data),
        char_count=len(parsed["text"]),
        chunk_count=len(chunks),
    )
    db.insert_chunks(material_id, chunks)
    agent.enqueue_enrichment(material_id)
    return {
        "id": material_id,
        "file": safe_name,
        "title": parsed["title"] or Path(safe_name).stem,
        "type": parsed["type"],
        "characters": len(parsed["text"]),
        "chunks": len(chunks),
        "status": "pending",
    }


def _get_material_or_404(material_id: int) -> dict[str, Any]:
    material = db.get_material(material_id)
    if not material:
        raise ApiError(404, "NOT_FOUND", "资料不存在")
    return material


# ---------------------------------------------------------------- 异常处理


@app.exception_handler(ApiError)
async def api_error_handler(_: Any, exc: ApiError) -> JSONResponse:
    return JSONResponse(status_code=exc.status, content={"error": {"code": exc.code, "message": exc.message}})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Any, exc: RequestValidationError) -> JSONResponse:
    errors = exc.errors()
    first = errors[0] if errors else {}
    location = ".".join(str(part) for part in first.get("loc", []))
    message = first.get("msg", "参数不合法")
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "VALIDATION_ERROR", "message": f"{location}: {message}" if location else message}},
    )


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(_: Any, exc: StarletteHTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": f"HTTP_{exc.status_code}", "message": str(exc.detail)}},
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(_: Any, exc: Exception) -> JSONResponse:
    print(f"[api] 未处理异常：{exc}")
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": f"服务器内部错误：{exc}"}},
    )


# ---------------------------------------------------------------- 路由


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


# Swagger UI 各版本均无法为 array of binary 渲染文件选择按钮，
# 因此 /docs 采用自定义页面：顶部是可直接使用的上传面板，下方嵌入 Swagger UI 浏览全部接口。
from fastapi.openapi.docs import get_redoc_html  # noqa: E402

DOCS_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__ - 接口面板</title>
<link type="text/css" rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
<style>
  :root { --teal: #0f3d36; --teal-2: #155e52; --accent: #d8b66b; --bg: #f4f7f6; --line: #d8e2df; }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); font-family: "Segoe UI", "Microsoft YaHei", sans-serif; color: #17302c; }
  .panel { background: #fff; border-bottom: 1px solid var(--line); padding: 28px 32px 24px; }
  .panel h1 { margin: 0 0 4px; font-size: 22px; color: var(--teal); }
  .panel .sub { margin: 0 0 18px; color: #5c716d; font-size: 13px; }
  .panel .sub a { color: var(--teal-2); }
  .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 16px; max-width: 1200px; }
  .card { border: 1px solid var(--line); border-radius: 12px; padding: 16px 18px; background: #fbfdfc; }
  .card h2 { margin: 0 0 10px; font-size: 15px; color: var(--teal); display: flex; align-items: center; gap: 8px; }
  .card h2 .tag { font-size: 11px; font-weight: 600; color: #fff; background: var(--teal-2); border-radius: 4px; padding: 1px 6px; }
  .hint { font-size: 12px; color: #7d8f8c; margin: 6px 0 0; line-height: 1.6; }
  .drop { border: 2px dashed var(--line); border-radius: 10px; padding: 18px; text-align: center; color: #5c716d; font-size: 13px; cursor: pointer; transition: .15s; background: #fff; }
  .drop:hover, .drop.over { border-color: var(--teal-2); color: var(--teal); background: #f0f7f5; }
  .drop strong { color: var(--teal); }
  input[type=file] { display: none; }
  .row { display: flex; gap: 10px; margin-top: 12px; align-items: center; }
  .row input[type=text] { flex: 1; padding: 9px 12px; border: 1px solid var(--line); border-radius: 8px; font-size: 13px; }
  button { background: var(--teal); color: #fff; border: 0; border-radius: 8px; padding: 9px 18px; font-size: 13px; cursor: pointer; }
  button:hover { background: var(--teal-2); }
  button:disabled { opacity: .55; cursor: default; }
  button.ghost { background: #fff; color: var(--teal); border: 1px solid var(--line); }
  .files { margin-top: 8px; font-size: 12px; color: #415652; max-height: 90px; overflow: auto; }
  .result { margin-top: 12px; font-size: 12px; display: none; }
  .result.show { display: block; }
  .result .ok { color: #1c7a4d; }
  .result .err { color: #b3261e; }
  .result .item { border-top: 1px dashed var(--line); padding: 6px 0; line-height: 1.7; }
  .result a { color: var(--teal-2); }
  #swagger-ui { max-width: 1460px; margin: 0 auto; }
  .statusbar { display: flex; gap: 16px; flex-wrap: wrap; font-size: 12px; color: #5c716d; margin-top: 14px; }
  .statusbar b { color: var(--teal); font-weight: 600; }
  .dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 4px; vertical-align: 1px; }
  .dot.on { background: #2ea36b; } .dot.off { background: #c8a24a; }
</style>
</head>
<body>
<div class="panel">
  <h1>荆楚非遗 AI 文化旅游平台 · 接口面板</h1>
  <p class="sub">上传资料自动解析入库；下方为自动生成的 Swagger UI，可浏览并调用全部接口。<a href="/openapi.json" target="_blank">OpenAPI JSON</a> · <a href="/redoc" target="_blank">ReDoc</a> · <a href="/api/health" target="_blank">健康检查</a></p>
  <div class="statusbar" id="statusbar">正在读取服务状态…</div>
  <div class="cards">
    <div class="card">
      <h2><span class="tag">POST /api/materials</span>上传资料文件</h2>
      <label class="drop" id="drop">
        <strong>点击选择文件</strong> 或拖拽到此处<br>支持 Word / Excel / PDF / 网页 / 文本 / MP4，最多 10 个
        <input id="fileInput" type="file" multiple accept=".docx,.doc,.pdf,.xlsx,.xls,.csv,.html,.htm,.txt,.md,.mp4">
      </label>
      <div class="files" id="fileList"></div>
      <div class="row">
        <button id="uploadBtn" disabled>上传并解析</button>
        <button class="ghost" id="clearBtn">清空</button>
      </div>
      <p class="hint">MP4 会自动转写并切分章节；处理进度可在「资料列表」中查看。</p>
      <div class="result" id="uploadResult"></div>
    </div>
    <div class="card">
      <h2><span class="tag">POST /api/materials/url</span>抓取网页入库</h2>
      <div class="row">
        <input type="text" id="urlInput" placeholder="https://example.com/article">
        <button id="urlBtn">抓取</button>
      </div>
      <p class="hint">抓取网页正文，剔除导航与脚本后入库，供问答检索使用。</p>
      <div class="result" id="urlResult"></div>
      <div class="row" style="margin-top:18px">
        <button class="ghost" onclick="window.open('/api/materials','_blank')">查看资料列表 JSON</button>
        <button class="ghost" onclick="window.open('/api/chapters','_blank')">查看章节归档 JSON</button>
      </div>
    </div>
  </div>
</div>
<div id="swagger-ui"></div>
<script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
<script>
window.onload = () => {
  window.ui = SwaggerUIBundle({ url: "/openapi.json", dom_id: "#swagger-ui", deepLinking: true, docExpansion: "none" });
  initPanel();
};

function esc(s){ return String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])); }

async function loadStatus(){
  try {
    const h = await (await fetch("/api/health")).json();
    const dot = on => `<span class="dot ${on?"on":"off"}"></span>`;
    document.getElementById("statusbar").innerHTML =
      `${dot(true)}<b>服务正常</b>` +
      `${dot(h.llm.configured)}智能体：${h.llm.configured ? "已配置 " + esc(h.llm.model) : "未配置（本地模式）"}` +
      `${dot(h.asr.configured)}语音识别：${h.asr.configured ? "已配置" : "未配置"}` +
      `<span>资料 <b>${h.stats.materials}</b> · 章节 <b>${h.stats.chapters||0}</b> · 提问 <b>${h.stats.questions}</b></span>`;
  } catch(e){ document.getElementById("statusbar").textContent = "无法连接后端：" + e; }
}

function initPanel(){
  loadStatus();
  const input = document.getElementById("fileInput");
  const drop = document.getElementById("drop");
  const list = document.getElementById("fileList");
  const btn = document.getElementById("uploadBtn");
  const result = document.getElementById("uploadResult");
  let files = [];

  const render = () => {
    list.innerHTML = files.map((f,i)=>`${i+1}. ${esc(f.name)}（${(f.size/1048576).toFixed(2)} MB） <a href="javascript:void 0" data-i="${i}" class="rm">移除</a>`).join("<br>");
    btn.disabled = !files.length;
  };
  list.onclick = e => { if(e.target.classList.contains("rm")){ files.splice(Number(e.target.dataset.i),1); render(); } };
  input.onchange = () => { files = [...files, ...input.files].slice(0,10); input.value=""; render(); };
  drop.ondragover = e => { e.preventDefault(); drop.classList.add("over"); };
  drop.ondragleave = () => drop.classList.remove("over");
  drop.ondrop = e => { e.preventDefault(); drop.classList.remove("over"); files = [...files, ...e.dataTransfer.files].slice(0,10); render(); };
  document.getElementById("clearBtn").onclick = () => { files=[]; render(); result.className="result"; };

  btn.onclick = async () => {
    if(!files.length) return;
    btn.disabled = true; btn.textContent = "上传中…";
    const fd = new FormData();
    files.forEach(f => fd.append("files", f));
    try {
      const res = await fetch("/api/materials", { method: "POST", body: fd });
      const data = await res.json();
      const rows = (data.items||[]).map(it => it.error
        ? `<div class="item err">✗ ${esc(it.file||"文件")}：${esc(it.error)}</div>`
        : `<div class="item ok">✓ ${esc(it.title||it.file)}（${esc(it.type)}）· 状态 ${esc(it.status||"")} · <a href="/api/materials/${it.id}" target="_blank">详情 #${it.id}</a>${it.type==="video" ? ` · <a href="/api/materials/${it.id}/chapters" target="_blank">章节</a>` : ""}</div>`);
      result.innerHTML = rows.join("") + `<div class="item">抽取模式：${esc(data.extractMode)}，失败 ${data.failed} 个。视频与抽取为异步，稍后刷新详情查看。</div>`;
      result.className = "result show";
      if(!data.failed){ files=[]; render(); }
      loadStatus();
    } catch(e){ result.innerHTML = `<div class="item err">请求失败：${esc(e)}</div>`; result.className="result show"; }
    btn.disabled = false; btn.textContent = "上传并解析";
  };

  const urlBtn = document.getElementById("urlBtn");
  const urlInput = document.getElementById("urlInput");
  const urlResult = document.getElementById("urlResult");
  urlBtn.onclick = async () => {
    const url = urlInput.value.trim();
    if(!url) return;
    urlBtn.disabled = true; urlBtn.textContent = "抓取中…";
    try {
      const res = await fetch("/api/materials/url", { method:"POST", headers:{"content-type":"application/json"}, body: JSON.stringify({url}) });
      const data = await res.json();
      urlResult.innerHTML = res.ok
        ? `<div class="item ok">✓ ${esc(data.title)} · ${data.characters} 字 · <a href="/api/materials/${data.id}" target="_blank">详情 #${data.id}</a></div>`
        : `<div class="item err">✗ ${esc((data.error&&data.error.message)||JSON.stringify(data))}</div>`;
      urlResult.className = "result show";
      loadStatus();
    } catch(e){ urlResult.innerHTML = `<div class="item err">请求失败：${esc(e)}</div>`; urlResult.className="result show"; }
    urlBtn.disabled = false; urlBtn.textContent = "抓取";
  };
}
</script>
</body>
</html>
"""


@app.get("/docs", include_in_schema=False)
def custom_swagger_docs():
    return HTMLResponse(DOCS_HTML.replace("__TITLE__", app.title))


@app.get("/redoc", include_in_schema=False)
def custom_redoc():
    return get_redoc_html(openapi_url="/openapi.json", title=f"{app.title} - ReDoc")


@app.get("/api/health", response_model=HealthResponse, tags=["系统"], summary="健康检查")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "service": "jingchu-heritage-api",
        "database": "sqlite",
        "llm": llm.llm_status(),
        "asr": llm.asr_status(),
        "ue": unreal.ue_status(),
        "queue": agent.queue_size(),
        "videoQueue": video.video_queue_size(),
        "stats": db.get_stats(),
        "time": db.now(),
    }


@app.get("/api/stats", response_model=Stats, tags=["系统"], summary="资料统计")
def stats() -> dict[str, Any]:
    return db.get_stats()


@app.get(
    "/api/analytics/summary",
    tags=["运营"],
    summary="内容运营看板（完整度 / 问答 / 缺口，只读）",
)
def analytics_summary() -> dict[str, Any]:
    return analytics.summary()


@app.get(
    "/api/heritage",
    response_model=HeritageListResponse,
    tags=["名录"],
    summary="荆楚非遗名录（按关键词、类别、地区、批次筛选）",
)
def list_heritage(
    q: str = Query(default="", description="名称 / 简介 / 地区 / 保护单位关键词"),
    category: str = Query(default="", description="十大门类，如 传统美术"),
    region: str = Query(default="", description="申报地区，如 武汉市江汉区"),
    batch: str = Query(default="", description="批次，如 2008 · 第二批"),
    level: str = Query(default="", description="级别，如 国家级"),
    limit: int = Query(default=24, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    return heritage.list_items(
        q=q.strip(),
        category=category.strip(),
        region=region.strip(),
        batch=batch.strip(),
        level=level.strip(),
        limit=limit,
        offset=offset,
    )


@app.get(
    "/api/heritage/{slug}",
    response_model=HeritageDetail,
    tags=["名录"],
    summary="非遗项目详情（含官方来源与核验日期）",
)
def heritage_detail(slug: str) -> dict[str, Any]:
    item = heritage.get_item(slug)
    if not item:
        raise ApiError(404, "NOT_FOUND", "非遗项目不存在")
    return item


@app.get(
    "/api/sites",
    response_model=SiteListResponse,
    tags=["地图"],
    summary="荆楚文化坐标（博物馆 / 传习所 / 景区）",
)
def list_sites(
    city: str = Query(default="", description="城市，如 荆州市"),
    type: str = Query(default="", description="类型，如 博物馆"),
) -> dict[str, Any]:
    return heritage.list_sites(city=city.strip(), type=type.strip())


@app.get(
    "/api/inheritors",
    response_model=InheritorListResponse,
    tags=["传承人"],
    summary="代表性传承人（按姓名/项目/地区/门类筛选）",
)
def inheritor_list(
    q: str = Query(default="", description="姓名 / 项目 / 简介 / 地区关键词"),
    category: str = Query(default="", description="十大门类"),
    heritage_slug: str = Query(default="", alias="heritage", description="限定某个非遗项目 slug"),
    city: str = Query(default="", description="城市"),
    limit: int = Query(default=16, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    return heritage.list_inheritors(
        q=q.strip(), category=category.strip(), heritage_slug=heritage_slug.strip(),
        city=city.strip(), limit=limit, offset=offset,
    )


@app.get(
    "/api/inheritors/{slug}",
    response_model=InheritorSummary,
    tags=["传承人"],
    summary="传承人详情（含官方档案链接）",
)
def inheritor_detail(slug: str) -> dict[str, Any]:
    item = heritage.get_inheritor(slug)
    if not item:
        raise ApiError(404, "NOT_FOUND", "传承人不存在")
    return item


@app.post(
    "/api/materials",
    response_model=UploadResponse,
    status_code=201,
    tags=["资料"],
    summary="上传资料（Word/Excel/PDF/网页/MP4）",
)
def upload_materials(
    files: list[UploadFile] = File(..., description="可一次上传多个文件；视频自动转写并分章，最多 10 个"),
) -> dict[str, Any]:
    if len(files) > 10:
        raise ApiError(400, "TOO_MANY_FILES", "一次最多上传 10 个文件")
    items: list[dict[str, Any]] = []
    failed = 0
    for upload in files:
        data = upload.file.read()
        try:
            items.append(_ingest_file(upload.filename or "upload", data, upload.content_type or ""))
        except ApiError as error:
            items.append({"file": upload.filename, "error": error.message})
            failed += 1
        except Exception as error:  # noqa: BLE001
            items.append({"file": upload.filename, "error": str(error)})
            failed += 1
    return {
        "items": items,
        "failed": failed,
        "extractMode": "agent" if config.LLM_CONFIGURED else "local",
        "asrConfigured": config.ASR_CONFIGURED,
    }


@app.post(
    "/api/materials/url",
    response_model=UrlImportResponse,
    status_code=201,
    tags=["资料"],
    summary="抓取网页正文入库",
)
async def import_url(payload: UrlImportRequest) -> dict[str, Any]:
    try:
        parsed = await run_in_threadpool(parsers.parse_url, payload.url)
    except ValueError as error:
        raise ApiError(422, "URL_FETCH_FAILED", str(error)) from error
    if not parsed["text"].strip():
        raise ApiError(422, "EMPTY_CONTENT", "网页未提取到正文")
    chunks = parsers.chunk_text(parsed["text"])
    if not chunks:
        raise ApiError(422, "EMPTY_CONTENT", "网页正文过短，未能形成有效资料块")
    material_id = db.insert_material(
        title=parsed["title"],
        source_type="url",
        source_name=parsed.get("sourceName") or payload.url,
        stored_path=None,
        sha256=None,
        size=len(parsed["text"].encode("utf-8")),
        char_count=len(parsed["text"]),
        chunk_count=len(chunks),
    )
    db.insert_chunks(material_id, chunks)
    agent.enqueue_enrichment(material_id)
    return {
        "id": material_id,
        "title": parsed["title"],
        "url": payload.url,
        "characters": len(parsed["text"]),
        "chunks": len(chunks),
        "status": "pending",
    }


@app.get(
    "/api/unreal/stream",
    response_model=StreamInfoResponse,
    tags=["虚幻引擎"],
    summary="获取虚幻引擎渲染接入信息（前端据此切换 3D 渲染）",
)
def unreal_stream() -> dict[str, Any]:
    return unreal.stream_info()


@app.get(
    "/api/unreal/status",
    response_model=UeStatus,
    tags=["虚幻引擎"],
    summary="虚幻引擎渲染接入状态与服务探测",
)
def unreal_status() -> dict[str, Any]:
    status = unreal.ue_status()
    status["reachable"] = unreal.probe_ue()
    return status


# ---------------------------------------------------------------- UE 展厅 / 桥协议路由


@app.websocket("/api/bridge/ws/{session_id}")
async def bridge_ws(websocket: WebSocket, session_id: str) -> None:
    """APP ↔ UE 实时通道。

    消息格式（双向 JSON）：
      下行  {"kind": "command", "type": "set.language", "payload": {...}}
      上行  {"kind": "event",   "event": {"type": "exhibit.clicked", ...}}
      响应  {"ok": true, "record": {...}, "pendingEvents": [...], "seq": n}
    同步 REST 仍可用；WS 适合 UE 常驻连接、低延迟双向。
    """
    if bridge.get_session(session_id) is None:
        await websocket.close(code=4404)
        return
    await websocket.accept()
    try:
        while True:
            message = await websocket.receive_json()
            kind = str(message.get("kind") or "").strip()
            try:
                if kind == "command":
                    record = bridge.send_command(
                        session_id,
                        {"type": message.get("type"), "payload": message.get("payload") or {}},
                    )
                elif kind == "event":
                    record = bridge.post_event(session_id, message.get("event") or {})
                else:
                    await websocket.send_json({"ok": False, "error": "unknown kind"})
                    continue
            except KeyError:
                await websocket.close(code=4404)
                return
            session = bridge.get_session(session_id)
            await websocket.send_json(
                {
                    "ok": True,
                    "record": record,
                    "seq": session["seq"] if session else 0,
                    "pendingEvents": bridge.poll_events(session_id, 0)[-5:] if kind == "command" else [],
                }
            )
    except WebSocketDisconnect:
        return



@app.get(
    "/api/halls",
    response_model=HallListResponse,
    tags=["展厅"],
    summary="展厅资源清单（按需下载用）",
)
def list_halls() -> dict[str, Any]:
    items = halls.list_halls()
    return {"total": len(items), "items": items}


@app.get(
    "/api/halls/{slug}",
    response_model=HallDetail,
    tags=["展厅"],
    summary="展厅详情：分包、展品点位、游览模式",
)
def get_hall(slug: str) -> dict[str, Any]:
    hall = halls.get_hall(slug)
    if not hall:
        raise ApiError(404, "HALL_NOT_FOUND", "展厅不存在")
    return hall


@app.get(
    "/api/halls/{slug}/session",
    response_model=SessionConfigResponse,
    tags=["展厅"],
    summary="APP 下发 UE 的会话配置（选包 + 游览模式 + 锚点）",
)
def hall_session(
    slug: str,
    language: Literal["zh", "en", "ja", "ko", "de"] = Query(default="zh"),
    deviceScore: int = Query(default=100, ge=0, le=100, description="设备性能评分，用于选画质档位"),
    quality: Literal["low", "medium", "high"] | None = Query(default=None, description="强制指定画质，留空按 deviceScore 选"),
    mode: Literal["free", "spirit", "auto", "scholar"] = Query(default="free"),
) -> dict[str, Any]:
    hall = halls.get_hall(slug)
    if not hall:
        raise ApiError(404, "HALL_NOT_FOUND", "展厅不存在")
    return halls.build_session_config(
        hall, language=language, quality=quality, device_score=deviceScore, mode=mode
    )


@app.post(
    "/api/ue/event",
    tags=["展厅"],
    summary="UE 上行事件（展品点击 / 位置回传），服务端补齐 APP 侧文案与资料链接",
)
def ue_event(payload: UeEventRequest) -> dict[str, Any]:
    return halls.parse_ue_event(payload.model_dump())



# ---------------------------------------------------------------- 桥会话 / 画质 / 导览 / 坐标


@app.get(
    "/api/quality/tiers",
    tags=["展厅"],
    summary="画质分级表（Lumen/Nanite/分辨率/目标帧率）",
)
def quality_tiers() -> dict[str, Any]:
    tiers = halls.quality_tiers()
    return {"total": len(tiers), "tiers": tiers}


# ---------------------------------------------------------------- 声学实验室 / 基因图谱 / 策展 / 引用


@app.get(
    "/api/acoustics/bells",
    tags=["展厅"],
    summary="曾侯乙编钟声学数据（一钟双音实验室）",
)
def acoustics_bells() -> dict[str, Any]:
    return acoustics.bell_data()


@app.get(
    "/api/graph",
    tags=["名录"],
    summary="文化基因图谱：项目 ↔ 传承人 ↔ 门类 ↔ 地域",
)
def culture_graph(
    category: str = Query(default="", description="限定门类，留空则展示全部门类"),
    limit: int = Query(default=80, ge=6, le=200, description="项目节点上限"),
) -> dict[str, Any]:
    return graph.build_graph(category=category, limit=limit)


@app.post(
    "/api/curator/plan",
    tags=["名录"],
    summary="AI 策展人：按时长/兴趣/城市生成观展路线",
)
def curator_plan(payload: CuratorPlanRequest) -> dict[str, Any]:
    return curator.plan(
        minutes=payload.minutes,
        interests=payload.interests,
        city=payload.city,
        language=payload.language,
        include_sites=payload.includeSites,
    )


@app.get(
    "/api/heritage/{slug}/citation",
    tags=["名录"],
    summary="导出学术引用（APA / Chicago / BibTeX / RIS）",
)
def heritage_citation(
    slug: str,
    style: str = Query(default="apa", description="apa | chicago | bibtex | ris"),
) -> dict[str, Any]:
    item = heritage.get_item(slug)
    if not item:
        raise ApiError(404, "HERITAGE_NOT_FOUND", "名录条目不存在")
    return citation.format_citation(item, style)



@app.get(
    "/api/halls/{slug}/manifest",
    tags=["展厅"],
    summary="展厅资源清单（带 ETag，支持 If-None-Match 返回 304）",
)
def hall_manifest(
    slug: str,
    response: Response,
    if_none_match: str | None = Header(default=None, alias="If-None-Match"),
) -> Any:
    hall = halls.get_hall(slug)
    if not hall:
        raise ApiError(404, "HALL_NOT_FOUND", "展厅不存在")
    payload = halls.manifest(hall)
    etag = payload["etag"]
    cache_headers = {"ETag": etag, "Cache-Control": "private, max-age=60"}
    if if_none_match and if_none_match.strip() == etag:
        return Response(status_code=304, headers=cache_headers)
    for key, value in cache_headers.items():
        response.headers[key] = value
    return payload


@app.get(
    "/api/halls/{slug}/packages/{quality}/download",
    tags=["展厅"],
    summary="资源包短时效签名下载链接",
)
def hall_package_download(
    slug: str,
    quality: Literal["low", "medium", "high"],
    ttl: int = Query(default=0, ge=0, le=3600, description="签名有效期秒数，0 用服务端默认"),
) -> dict[str, Any]:
    hall = halls.get_hall(slug)
    if not hall:
        raise ApiError(404, "HALL_NOT_FOUND", "展厅不存在")
    package = halls.package_for(hall, quality)
    if not package:
        raise ApiError(404, "PACKAGE_NOT_FOUND", "该画质档位没有资源包")
    signed = halls.sign_package(package["url"], ttl=ttl or None)
    return {
        "hallSlug": slug,
        "quality": quality,
        "sizeMb": package["sizeMb"],
        "hash": package["hash"],
        "version": package["version"],
        **signed,
    }


@app.get(
    "/api/halls/{slug}/packages/{quality}/download/verify",
    tags=["展厅"],
    summary="校验签名下载链接是否有效",
)
def hall_package_verify(
    slug: str,
    quality: Literal["low", "medium", "high"],
    url: str = Query(description="签名中的原始地址"),
    exp: int = Query(description="过期时间戳"),
    sig: str = Query(description="签名"),
) -> dict[str, Any]:
    return {
        "hallSlug": slug,
        "quality": quality,
        "valid": halls.verify_signature(url, exp, sig),
    }


@app.post(
    "/api/admin/halls/{slug}/packages/{quality}",
    tags=["展厅"],
    summary="发布新的资源包版本（需管理员令牌）",
)
def admin_publish_package(
    slug: str,
    quality: Literal["low", "medium", "high"],
    payload: PackagePublishRequest,
    actor: str = Depends(require_admin),
    _: None = Depends(admin_rate_guard),
) -> dict[str, Any]:
    if halls.get_hall(slug) is None:
        raise ApiError(404, "HALL_NOT_FOUND", "展厅不存在")
    invalid = halls.validate_package_url(payload.url)
    if invalid:
        raise ApiError(422, "INVALID_PACKAGE_URL", invalid)
    try:
        updated = halls.publish_package(
            slug,
            quality,
            url=payload.url,
            size_mb=payload.sizeMb,
            digest=payload.hash,
            version=payload.version,
            actor=actor,
            note=payload.note,
        )
    except KeyError:
        raise ApiError(404, "PACKAGE_NOT_FOUND", "该画质档位没有资源包")
    if updated is None:
        raise ApiError(404, "HALL_NOT_FOUND", "展厅不存在")
    return updated


@app.get(
    "/api/admin/halls/{slug}/packages",
    tags=["展厅"],
    summary="资源包更新历史（需管理员令牌）",
)
def admin_package_history(
    slug: str,
    limit: int = Query(default=20, ge=1, le=200),
    actor: str = Depends(require_admin),
    _: None = Depends(admin_rate_guard),
) -> dict[str, Any]:
    if halls.get_hall(slug) is None:
        raise ApiError(404, "HALL_NOT_FOUND", "展厅不存在")
    return {"hallSlug": slug, "items": halls.package_history(slug, limit)}



@app.get(
    "/api/halls/{slug}/coordinates",
    tags=["展厅"],
    summary="统一坐标体系：虚拟坐标 ↔ 现实坐标 ↔ 锚点",
)
def hall_coordinates(slug: str) -> dict[str, Any]:
    payload = halls.coordinate_map(slug)
    if not payload:
        raise ApiError(404, "HALL_NOT_FOUND", "展厅不存在")
    return payload


@app.get(
    "/api/halls/{slug}/spirit-route",
    tags=["展厅"],
    summary="精灵导览路线（虚拟 NavMesh 与实体感应避障分离）",
)
def hall_spirit_route(slug: str, mode: Literal["spirit", "auto", "scholar", "free"] = Query(default="spirit")) -> dict[str, Any]:
    payload = halls.spirit_route(slug, mode)
    if not payload:
        raise ApiError(404, "HALL_NOT_FOUND", "展厅不存在")
    return payload


@app.post(
    "/api/bridge/sessions",
    status_code=201,
    tags=["展厅"],
    summary="创建 APP↔UE 桥会话，返回下发给 UE 的初始配置",
)
def bridge_create(payload: BridgeCreateRequest) -> dict[str, Any]:
    try:
        session = bridge.create_session(
            payload.hallSlug,
            language=payload.language,
            quality=payload.quality,
            device_score=payload.deviceScore,
            mode=payload.mode,
        )
    except KeyError:
        raise ApiError(404, "HALL_NOT_FOUND", "展厅不存在")
    return {
        "sessionId": session["sessionId"],
        "hallSlug": session["hallSlug"],
        "config": session["config"],
        "createdAt": session["createdAt"],
    }


@app.get(
    "/api/bridge/sessions/{session_id}",
    tags=["展厅"],
    summary="桥会话快照（当前配置与消息计数）",
)
def bridge_snapshot(session_id: str) -> dict[str, Any]:
    snapshot = bridge.snapshot(session_id)
    if not snapshot:
        raise ApiError(404, "SESSION_NOT_FOUND", "会话不存在")
    return snapshot


@app.delete(
    "/api/bridge/sessions/{session_id}",
    tags=["展厅"],
    summary="关闭桥会话",
)
def bridge_drop(session_id: str) -> dict[str, Any]:
    if not bridge.drop_session(session_id):
        raise ApiError(404, "SESSION_NOT_FOUND", "会话不存在")
    return {"ok": True, "sessionId": session_id}


@app.post(
    "/api/bridge/sessions/{session_id}/commands",
    tags=["展厅"],
    summary="APP 下发指令给 UE（语言/模式/画质/聚焦展品）",
)
def bridge_command(session_id: str, payload: BridgeCommandRequest) -> dict[str, Any]:
    try:
        record = bridge.send_command(session_id, payload.model_dump())
    except KeyError:
        raise ApiError(404, "SESSION_NOT_FOUND", "会话不存在")
    return record


@app.get(
    "/api/bridge/sessions/{session_id}/commands",
    tags=["展厅"],
    summary="UE 拉取待执行指令（after 为上次 seq）",
)
def bridge_commands(session_id: str, after: int = Query(default=0, ge=0)) -> dict[str, Any]:
    try:
        items = bridge.poll_commands(session_id, after)
    except KeyError:
        raise ApiError(404, "SESSION_NOT_FOUND", "会话不存在")
    return {"items": items, "nextAfter": items[-1]["seq"] if items else after}


@app.post(
    "/api/bridge/sessions/{session_id}/events",
    status_code=201,
    tags=["展厅"],
    summary="UE 上报事件（展品点击/位置/就绪），服务端补齐 APP 侧文案",
)
def bridge_post_event(session_id: str, payload: UeEventRequest) -> dict[str, Any]:
    try:
        record = bridge.post_event(session_id, payload.model_dump())
    except KeyError:
        raise ApiError(404, "SESSION_NOT_FOUND", "会话不存在")
    return record


@app.get(
    "/api/bridge/sessions/{session_id}/events",
    tags=["展厅"],
    summary="APP 拉取 UE 事件（after 为上次 seq）",
)
def bridge_events(session_id: str, after: int = Query(default=0, ge=0)) -> dict[str, Any]:
    try:
        items = bridge.poll_events(session_id, after)
    except KeyError:
        raise ApiError(404, "SESSION_NOT_FOUND", "会话不存在")
    return {"items": items, "nextAfter": items[-1]["seq"] if items else after}



@app.get(
    "/api/materials",
    response_model=MaterialListResponse,
    tags=["资料"],
    summary="资料列表（可按关键词与类型筛选）",
)
def list_materials(
    q: str = Query(default="", description="标题 / 摘要 / 文件名关键词"),
    type: str = Query(default="", description="资料类型，如 video、docx、pdf、url"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    result = db.list_materials(q=q.strip(), type=type.strip(), limit=limit, offset=offset)
    return {**result, "limit": limit, "offset": offset}


@app.get(
    "/api/chapters",
    response_model=ChapterArchiveResponse,
    tags=["章节"],
    summary="章节归档（可按分类或资料筛选）",
)
def chapter_archive(
    category: str = Query(default="", description="资料分类，如 陶瓷技艺"),
    materialId: int = Query(default=0, ge=0, description="限定某一份资料"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    result = db.list_chapters(category=category.strip(), material_id=materialId, limit=limit, offset=offset)
    return {**result, "limit": limit, "offset": offset}


@app.get(
    "/api/materials/{material_id}",
    response_model=MaterialDetail,
    tags=["资料"],
    summary="资料详情",
)
def material_detail(
    material_id: int,
    chunks: int = Query(default=0, description="传 1 返回分块正文"),
    chapters: int = Query(default=0, description="传 1 返回视频章节"),
) -> dict[str, Any]:
    material = _get_material_or_404(material_id)
    payload = dict(material)
    if chunks == 1:
        payload["chunks"] = db.get_chunks(material_id)
    if chapters == 1:
        payload["chapters"] = db.get_chapters_by_material(material_id)
    return payload


@app.get(
    "/api/materials/{material_id}/chapters",
    response_model=ChapterListResponse,
    tags=["章节"],
    summary="某份视频资料的章节与知识点",
)
def material_chapters(material_id: int) -> dict[str, Any]:
    material = _get_material_or_404(material_id)
    items = db.get_chapters_by_material(material_id)
    return {
        "materialId": material["id"],
        "title": material["title"],
        "durationSec": material.get("duration_sec"),
        "total": len(items),
        "items": items,
    }


@app.post(
    "/api/materials/{material_id}/enrich",
    status_code=202,
    tags=["资料"],
    summary="重新触发智能体抽取",
)
def enrich_material(material_id: int) -> dict[str, Any]:
    _get_material_or_404(material_id)
    db.update_material_progress(material_id, status="pending", error=None)
    agent.enqueue_enrichment(material_id)
    # 契约：前端 api.ts 的 enrich() 声明响应为 { id, status }；
    # queued 作为额外字段保留，向后兼容。
    return {"id": material_id, "status": "pending", "queued": True}


@app.delete("/api/materials/{material_id}", tags=["资料"], summary="删除资料及其章节")
def remove_material(material_id: int) -> dict[str, Any]:
    if not db.delete_material(material_id):
        raise ApiError(404, "NOT_FOUND", "资料不存在")
    # 契约：前端 api.ts 的 removeMaterial() 声明响应为 { ok }；
    # deleted / id 作为额外字段保留，向后兼容。
    return {"ok": True, "deleted": True, "id": material_id}


@app.post("/api/ask", response_model=AskResponse, tags=["问答"], summary="基于已入库资料回答问题")
def ask(payload: AskRequest) -> dict[str, Any]:
    started = time.perf_counter()
    material_ids = [int(item) for item in payload.materialIds if int(item) > 0]
    question = payload.question
    if retrieval.is_off_topic(question):
        matches = []
        score = 0.0
    else:
        pool = db.get_retrieval_pool(material_ids or None)
        if not material_ids:
            pool += heritage.retrieval_documents()
            if any(term in question for term in ("在哪", "地址", "博物馆", "传习", "景区", "地图", "路线", "导航", "坐标")):
                pool += heritage.site_documents()
            if any(term in question for term in ("有哪些", "哪些", "名录", "代表性", "总览", "多少项", "概况")):
                pool.append(heritage.overview_document())
        matches = retrieval.retrieve(question, pool, top_k=payload.topK)
        score = retrieval.confidence(question, matches)
        if score < 0.18:
            matches = []
            score = 0.0
    result = agent.answer_question(question, matches, payload.language)
    citations = retrieval.to_citations(matches)
    elapsed_ms = int((time.perf_counter() - started) * 1000)
    db.log_ask(
        question=payload.question,
        answer=result["answer"],
        mode=result["mode"],
        citations=citations,
        elapsed_ms=elapsed_ms,
    )
    return {
        "question": payload.question,
        "answer": result["answer"],
        "mode": result["mode"],
        "citations": citations,
        "matchedChunks": len(matches),
        "confidence": score,
        "elapsedMs": elapsed_ms,
        "notice": result.get("notice"),
    }


@app.get("/api/ask/history", tags=["问答"], summary="最近问答记录")
def ask_history(limit: int = Query(default=20, ge=1, le=100)) -> dict[str, Any]:
    items = db.recent_asks(limit)
    return {"total": len(items), "items": items}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="0.0.0.0", port=config.PORT)
