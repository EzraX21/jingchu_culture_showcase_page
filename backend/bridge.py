"""APP ↔ UE 双向通信桥。

UE 以嵌入式方式运行（Pixel Streaming 或原生插件），与 APP 之间需要一条
稳定的消息通道。本模块提供会话级的中转：

- 下行 command：APP 下发语言、画质、游览模式、跳转展品、开关精灵等
- 上行 event：UE 回传展品点击（anchorId）、精灵位置、就绪、心跳
- 两端各自轮询即可解耦，UE 掉线不阻塞 APP

工程约束（最佳实践）：
- 会话有 TTL，长时间无心跳自动回收，避免内存泄漏
- 会话总数有上限，超出时淘汰最久未活跃的会话
- 下行指令支持 clientId 幂等，重试不会重复执行
- 事件队列有上限，防止 UE 异常刷屏撑爆内存

协议版本：jingchu.ue.bridge/1
"""

from __future__ import annotations

import threading
import time
from typing import Any

from . import config, halls

_LOCK = threading.RLock()
_SESSIONS: dict[str, dict[str, Any]] = {}
_MAX_EVENTS = 200
_MAX_COMMANDS = 200
_MAX_IDEMPOTENCY = 200


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _purge_expired() -> None:
    """回收过期会话（调用方需持有 _LOCK）。"""
    now = time.time()
    for session_id in [sid for sid, session in _SESSIONS.items() if session["expiresAt"] < now]:
        _SESSIONS.pop(session_id, None)


def _evict_oldest() -> None:
    """超出容量时淘汰最久未活跃的会话（调用方需持有 _LOCK）。"""
    while len(_SESSIONS) >= config.BRIDGE_MAX_SESSIONS:
        oldest = min(_SESSIONS.values(), key=lambda session: session["lastSeenEpoch"])
        _SESSIONS.pop(oldest["sessionId"], None)


def _touch(session: dict[str, Any]) -> None:
    now = time.time()
    session["lastSeenEpoch"] = now
    session["expiresAt"] = now + config.BRIDGE_SESSION_TTL
    session["lastSeen"] = _now_iso()


def create_session(
    hall_slug: str,
    *,
    language: str = "zh",
    quality: str | None = None,
    device_score: int = 100,
    mode: str = "free",
) -> dict[str, Any]:
    hall = halls.get_hall(hall_slug)
    if not hall:
        raise KeyError(hall_slug)
    config_payload = halls.build_session_config(
        hall, language=language, quality=quality, device_score=device_score, mode=mode
    )
    session_id = config_payload["sessionId"]
    now = time.time()
    with _LOCK:
        _purge_expired()
        _evict_oldest()
        _SESSIONS[session_id] = {
            "sessionId": session_id,
            "hallSlug": hall_slug,
            "config": config_payload,
            "commands": [],
            "events": [],
            "processed": {},
            "seq": 0,
            "createdAt": _now_iso(),
            "lastSeen": _now_iso(),
            "lastSeenEpoch": now,
            "expiresAt": now + config.BRIDGE_SESSION_TTL,
        }
        return _SESSIONS[session_id]


def get_session(session_id: str) -> dict[str, Any] | None:
    with _LOCK:
        session = _SESSIONS.get(session_id)
        if session is None:
            return None
        if session["expiresAt"] < time.time():
            _SESSIONS.pop(session_id, None)
            return None
        return session


def list_sessions() -> list[dict[str, Any]]:
    with _LOCK:
        _purge_expired()
        return list(_SESSIONS.values())


def drop_session(session_id: str) -> bool:
    with _LOCK:
        return _SESSIONS.pop(session_id, None) is not None


def send_command(session_id: str, command: dict[str, Any]) -> dict[str, Any]:
    """APP -> UE 下行指令。

    支持：set.language / set.mode / set.quality / focus.exhibit / spirit.toggle
    若带 clientId，重复提交会直接返回首次结果（幂等）。
    """
    with _LOCK:
        session = _SESSIONS.get(session_id)
        if session is None:
            raise KeyError(session_id)
        kind = str(command.get("type") or "").strip()
        payload = dict(command.get("payload") or {})
        client_id = command.get("clientId")
        if client_id:
            cached = session["processed"].get(str(client_id))
            if cached is not None:
                return cached

        config_payload = session["config"]

        # 把配置变更同步写回会话配置，保证 UE 重新拉取时是最新状态
        if kind == "set.language" and payload.get("language"):
            config_payload["language"] = payload["language"]
        elif kind == "set.mode" and payload.get("mode"):
            config_payload["mode"] = payload["mode"]
            hall = halls.get_hall(session["hallSlug"])
            config_payload["tour"] = next(
                (t for t in (hall["tours"] if hall else []) if t["mode"] == payload["mode"]), None
            )
        elif kind == "set.quality" and payload.get("quality"):
            hall = halls.get_hall(session["hallSlug"])
            package = halls.package_for(hall, payload["quality"]) if hall else None
            if package:
                signed = halls.sign_package(package["url"])
                config_payload["quality"] = payload["quality"]
                config_payload["package"] = {
                    "url": signed["url"],
                    "sizeMb": package["sizeMb"],
                    "hash": package["hash"],
                    "version": package["version"],
                    "expiresAt": signed["expiresAt"],
                }

        session["seq"] += 1
        record = {
            "seq": session["seq"],
            "type": kind,
            "payload": payload,
            "at": _now_iso(),
        }
        session["commands"].append(record)
        if len(session["commands"]) > _MAX_COMMANDS:
            del session["commands"][: len(session["commands"]) - _MAX_COMMANDS]

        if client_id:
            session["processed"][str(client_id)] = record
            if len(session["processed"]) > _MAX_IDEMPOTENCY:
                # 简单淘汰最早写入的键
                for stale in list(session["processed"])[: len(session["processed"]) - _MAX_IDEMPOTENCY]:
                    session["processed"].pop(stale, None)

        _touch(session)
        return record


def post_event(session_id: str, event: dict[str, Any]) -> dict[str, Any]:
    """UE -> APP 上行事件，解析后补上 APP 侧文案与资料链接。"""
    with _LOCK:
        session = _SESSIONS.get(session_id)
        if session is None:
            raise KeyError(session_id)
        session["seq"] += 1
        parsed = halls.parse_ue_event(event)
        record = {
            "seq": session["seq"],
            "event": parsed,
            "at": _now_iso(),
        }
        session["events"].append(record)
        if len(session["events"]) > _MAX_EVENTS:
            del session["events"][: len(session["events"]) - _MAX_EVENTS]
        _touch(session)
        return record


def poll_commands(session_id: str, after: int = 0) -> list[dict[str, Any]]:
    with _LOCK:
        session = _SESSIONS.get(session_id)
        if session is None:
            raise KeyError(session_id)
        _touch(session)
        return [c for c in session["commands"] if c["seq"] > after]


def poll_events(session_id: str, after: int = 0) -> list[dict[str, Any]]:
    with _LOCK:
        session = _SESSIONS.get(session_id)
        if session is None:
            raise KeyError(session_id)
        _touch(session)
        return [e for e in session["events"] if e["seq"] > after]


def snapshot(session_id: str) -> dict[str, Any] | None:
    with _LOCK:
        session = _SESSIONS.get(session_id)
        if session is None:
            return None
        if session["expiresAt"] < time.time():
            _SESSIONS.pop(session_id, None)
            return None
        return {
            "sessionId": session["sessionId"],
            "hallSlug": session["hallSlug"],
            "config": session["config"],
            "seq": session["seq"],
            "createdAt": session["createdAt"],
            "lastSeen": session["lastSeen"],
            "expiresAt": session["expiresAt"],
            "ttlSeconds": config.BRIDGE_SESSION_TTL,
            "commandCount": len(session["commands"]),
            "eventCount": len(session["events"]),
        }
