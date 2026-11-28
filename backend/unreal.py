"""虚幻引擎（Unreal Engine）渲染接入。

UE 通过 Pixel Streaming 以服务形式运行，把 3D 场景渲染成流推送到浏览器。
浏览器端无法直接运行 UE，需由后端提供接入信息。本模块负责：

- 读取 UE 流服务配置（signaling 地址、流名、可选鉴权）
- 探测 UE 流服务是否存活
- 向前端提供渲染接入所需的流信息

前端据此可将现有 3D 展示切换为虚幻引擎渲染；未接入或不可达时回退原有渲染，
不影响前端接口契约。
"""

from __future__ import annotations

from typing import Any

import httpx

from . import config


def ue_status() -> dict[str, Any]:
    """虚幻引擎渲染接入状态（用于健康检查，仅反映配置，不做探测）。"""
    return {
        "configured": config.UE_CONFIGURED,
        "baseUrl": config.UE["stream_url"] if config.UE_CONFIGURED else None,
        "streamName": config.UE["stream_name"] if config.UE_CONFIGURED else None,
    }


def _headers() -> dict[str, str]:
    headers = {
        "user-agent": "JingchuHeritageBot/1.0 (UnrealEngine-Render)",
        "accept": "*/*",
    }
    if config.UE_CONFIGURED and config.UE["api_key"]:
        headers["authorization"] = f"Bearer {config.UE['api_key']}"
    return headers


def probe_ue() -> bool:
    """探测 UE 流服务是否存活：能返回任意 HTTP 响应即视为服务在线。"""
    if not config.UE_CONFIGURED:
        return False
    try:
        httpx.get(
            config.UE["stream_url"],
            headers=_headers(),
            timeout=config.UE["timeout"],
            follow_redirects=True,
        )
    except httpx.HTTPError:
        return False
    return True


def stream_info() -> dict[str, Any]:
    """前端渲染所需的虚幻引擎接入信息。

    renderMode 为 unreal 表示可走 UE 渲染，fallback 表示回退前端原有渲染。
    """
    configured = config.UE_CONFIGURED
    reachable = probe_ue() if configured else False
    return {
        "engine": "unreal",
        "configured": configured,
        "reachable": reachable,
        "renderMode": "unreal" if (configured and reachable) else "fallback",
        "signalingUrl": config.UE["stream_url"] if configured else None,
        "streamName": config.UE["stream_name"] if configured else None,
        "appPath": config.UE["app_path"] or None,
    }
