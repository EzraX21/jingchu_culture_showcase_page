"""APP ↔ UE 双向通信桥。

UE 以嵌入式方式运行（Pixel Streaming 或原生插件），与 APP 之间需要一条
稳定的消息通道。本模块提供会话级的中转：

- 下行 command：APP 下发语言、画质、游览模式、跳转展品、开关精灵等
- 上行 event：UE 回传展品点击（anchorId）、精灵位置、就绪、心跳
- 两端各自轮询即可解耦，UE 掉线不阻塞 APP，APP 重启不丢 UE 状态（进程内缓存）

协议版本：jingchu.ue.bridge/1
"""

from __future__ import annotations

import threading
import time
import uuid
from typing import Any

from . import halls

_LOCK = threading.RLock()
_SESSIONS: dict[str, dict[str, Any]] = {}
_MAX_EVENTS = 200


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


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
    config = halls.build_session_config(
        hall, language=language, quality=quality, device_score=device_score, mode=mode
    )
    session_id = config["sessionId"]
    with _LOCK:
        _SESSIONS[session_id] = {
            "sessionId": session_id,
            "hallSlug": hall_slug,
            "config": config,
            "commands": [],
            "events": [],
            "seq": 0,
            "createdAt": _now_iso(),
            "lastSeen": _now_iso(),
        }
    return _SESSIONS[session_id]


def get_session(session_id: str) -> dict[str, Any] | None:
    with _LOCK:
        return _SESSIONS.get(session_id)


def list_sessions() -> list[dict[str, Any]]:
    with _LOCK:
        return list(_SESSIONS.values())


def drop_session(session_id: str) -> bool:
    with _LOCK:
        return _SESSIONS.pop(session_id, None) is not None


def send_command(session_id: str, command: dict[str, Any]) -> dict[str, Any]:
    """APP -> UE 下行指令。

    支持：set.language / set.mode / set.quality / focus.exhibit / spirit.toggle
    """
    with _LOCK:
        session = _SESSIONS.get(session_id)
        if session is None:
            raise KeyError(session_id)
        kind = str(command.get("type") or "").strip()
        payload = dict(command.get("payload") or {})
        config = session["config"]

        # 把配置变更同步写回会话配置，保证 UE 重新拉取时是最新状态
        if kind == "set.language" and payload.get("language"):
            config["language"] = payload["language"]
        elif kind == "set.mode" and payload.get("mode"):
            config["mode"] = payload["mode"]
            tour = next((t for t in halls.get_hall(session["hallSlug"])["tours"] if t["mode"] == payload["mode"]), None)
            config["tour"] = tour
        elif kind == "set.quality" and payload.get("quality"):
            hall = halls.get_hall(session["hallSlug"])
            package = next((p for p in hall["packages"] if p["quality"] == payload["quality"]), None)
            if package:
                config["quality"] = payload["quality"]
                config["package"] = {
                    "url": package["url"],
                    "sizeMb": package["sizeMb"],
                    "hash": package["hash"],
                }

        session["seq"] += 1
        record = {
            "seq": session["seq"],
            "type": kind,
            "payload": payload,
            "at": _now_iso(),
        }
        session["commands"].append(record)
        session["lastSeen"] = _now_iso()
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
        session["lastSeen"] = _now_iso()
        return record


def poll_commands(session_id: str, after: int = 0) -> list[dict[str, Any]]:
    with _LOCK:
        session = _SESSIONS.get(session_id)
        if session is None:
            raise KeyError(session_id)
        return [c for c in session["commands"] if c["seq"] > after]


def poll_events(session_id: str, after: int = 0) -> list[dict[str, Any]]:
    with _LOCK:
        session = _SESSIONS.get(session_id)
        if session is None:
            raise KeyError(session_id)
        return [e for e in session["events"] if e["seq"] > after]


def snapshot(session_id: str) -> dict[str, Any] | None:
    with _LOCK:
        session = _SESSIONS.get(session_id)
        if session is None:
            return None
        return {
            "sessionId": session["sessionId"],
            "hallSlug": session["hallSlug"],
            "config": session["config"],
            "seq": session["seq"],
            "createdAt": session["createdAt"],
            "lastSeen": session["lastSeen"],
            "commandCount": len(session["commands"]),
            "eventCount": len(session["events"]),
        }
