"""OpenAI 兼容的大模型与语音识别调用。"""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from . import config


class LlmError(Exception):
    def __init__(self, message: str, status: int = 502) -> None:
        super().__init__(message)
        self.status = status


def llm_status() -> dict[str, Any]:
    return {
        "configured": config.LLM_CONFIGURED,
        "baseUrl": config.LLM["base_url"] if config.LLM_CONFIGURED else None,
        "model": config.LLM["model"] if config.LLM_CONFIGURED else None,
    }


def asr_status() -> dict[str, Any]:
    return {
        "configured": config.ASR_CONFIGURED,
        "baseUrl": config.ASR["base_url"] if config.ASR_CONFIGURED else None,
        "model": config.ASR["model"] if config.ASR_CONFIGURED else None,
    }


def chat(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.2,
    max_tokens: int = 1200,
    json_mode: bool = False,
) -> str:
    if not config.LLM_CONFIGURED:
        raise LlmError("未配置大模型：请在 .env 中设置 LLM_BASE_URL、LLM_API_KEY、LLM_MODEL", 503)
    payload: dict[str, Any] = {
        "model": config.LLM["model"],
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    try:
        response = httpx.post(
            f"{config.LLM['base_url']}/chat/completions",
            json=payload,
            headers={"authorization": f"Bearer {config.LLM['api_key']}"},
            timeout=config.LLM["timeout"],
        )
    except httpx.TimeoutException as error:
        raise LlmError("调用大模型失败：请求超时", 502) from error
    except httpx.HTTPError as error:
        raise LlmError(f"调用大模型失败：{error}", 502) from error
    if response.status_code >= 400:
        raise LlmError(f"大模型返回 {response.status_code}：{response.text[:300]}", 502)
    data = response.json()
    content = (((data.get("choices") or [{}])[0].get("message") or {}).get("content")) or ""
    if not str(content).strip():
        raise LlmError("大模型返回内容为空", 502)
    return str(content).strip()


def parse_json_reply(raw: str) -> Any:
    stripped = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.IGNORECASE)
    stripped = re.sub(r"```\s*$", "", stripped).strip()
    try:
        return json.loads(stripped)
    except ValueError:
        start, end = stripped.find("{"), stripped.rfind("}")
        if start >= 0 and end > start:
            return json.loads(stripped[start : end + 1])
        raise LlmError("大模型未返回合法 JSON", 502)


def transcribe_audio(file_path: str, filename: str) -> dict[str, Any]:
    """调用 OpenAI 兼容 /audio/transcriptions，返回 text/segments/language。"""
    if not config.ASR_CONFIGURED:
        raise LlmError("未配置语音识别：请在 .env 设置 ASR_BASE_URL、ASR_API_KEY", 503)
    try:
        with open(file_path, "rb") as handle:
            files = {"file": (filename, handle, "audio/mpeg")}
            data = {"model": config.ASR["model"], "response_format": "verbose_json"}
            if config.ASR["language"]:
                data["language"] = config.ASR["language"]
            response = httpx.post(
                f"{config.ASR['base_url']}/audio/transcriptions",
                files=files,
                data=data,
                headers={"authorization": f"Bearer {config.ASR['api_key']}"},
                timeout=config.ASR["timeout"],
            )
    except httpx.TimeoutException as error:
        raise LlmError("语音识别调用失败：请求超时", 502) from error
    except httpx.HTTPError as error:
        raise LlmError(f"语音识别调用失败：{error}", 502) from error
    if response.status_code >= 400:
        raise LlmError(f"语音识别返回 {response.status_code}：{response.text[:300]}", 502)
    try:
        payload = response.json()
    except ValueError:
        payload = {"text": response.text}
    segments = []
    for segment in payload.get("segments") or []:
        text = str(segment.get("text") or "").strip()
        if not text:
            continue
        segments.append(
            {
                "start": float(segment.get("start") or 0),
                "end": float(segment.get("end") or 0),
                "text": text,
            }
        )
    return {
        "text": str(payload.get("text") or "").strip(),
        "segments": segments,
        "language": str(payload.get("language") or ""),
    }
