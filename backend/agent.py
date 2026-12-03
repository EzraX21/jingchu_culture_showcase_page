"""智能体：异步资料抽取与问答生成（无 Key 自动回退本地）。"""

from __future__ import annotations

import queue
import threading
from typing import Any

from . import config, db, llm, retrieval

_enrich_queue: "queue.Queue[int]" = queue.Queue()
_pending: set[int] = set()
_lock = threading.RLock()
_started = False

LANGUAGE_NAMES = {"zh": "简体中文", "en": "English", "ja": "日本語", "ko": "한국어", "de": "Deutsch"}


def start_workers() -> None:
    global _started
    with _lock:
        if _started:
            return
        _started = True
        threading.Thread(target=_drain, daemon=True, name="enrich-worker").start()


def enqueue_enrichment(material_id: int) -> None:
    start_workers()
    with _lock:
        if material_id in _pending:
            return
        _pending.add(material_id)
        _enrich_queue.put(material_id)


def queue_size() -> int:
    with _lock:
        return len(_pending)


def _drain() -> None:
    while True:
        material_id = _enrich_queue.get()
        try:
            enrich_material(material_id)
        except Exception as error:  # noqa: BLE001
            print(f"[agent] #{material_id} 抽取失败：{error}")
            try:
                db.update_enrichment(
                    material_id, status="error", mode="local", error=str(error)[:300]
                )
            except Exception:  # noqa: BLE001
                pass
        finally:
            with _lock:
                _pending.discard(material_id)
            _enrich_queue.task_done()


def _local_enrichment(text: str, title: str) -> dict[str, Any]:
    return {
        "summary": text[:160] + ("…" if len(text) > 160 else ""),
        "keywords": retrieval.local_keywords(text),
        "category": retrieval.guess_category(text),
        "lang": retrieval.guess_language(text),
        "title": title,
    }


def enrich_material(material_id: int) -> None:
    material = db.get_material(material_id)
    if not material:
        return
    chunks = db.get_chunks(material_id)
    text = "\n\n".join(chunk["text"] for chunk in chunks).strip()
    if not text:
        db.update_enrichment(material_id, status="error", mode="local", error="资料没有可抽取的正文")
        return

    local = _local_enrichment(text, material["title"])
    if not config.LLM_CONFIGURED:
        db.update_enrichment(
            material_id,
            title=local["title"],
            summary=local["summary"],
            keywords=local["keywords"],
            category=local["category"],
            lang=local["lang"],
            status="ready",
            mode="local",
            error=None,
        )
        return

    try:
        raw = llm.chat(
            [
                {
                    "role": "system",
                    "content": (
                        "你是荆楚非遗资料整理智能体。阅读资料后只输出 JSON 对象："
                        "{\"summary\":\"不超过120字的中文摘要\",\"keywords\":[\"3-8个关键词\"],"
                        "\"category\":\"陶瓷技艺|礼乐文化|漆艺|刺绣织造|民俗节庆|学术研究|综合资料\","
                        "\"lang\":\"zh|en|ja|ko|de\"}。不要输出 JSON 以外的内容，不要编造资料中没有的信息。"
                    ),
                },
                {
                    "role": "user",
                    "content": f"资料标题：{material['title']}\n\n资料正文：\n{text[:6000]}",
                },
            ],
            json_mode=True,
            temperature=0.2,
            max_tokens=900,
        )
        data = llm.parse_json_reply(raw)
        summary = str(data.get("summary") or "").strip()[:300] or local["summary"]
        keywords = [str(item).strip() for item in data.get("keywords") or [] if str(item).strip()][:8]
        category = str(data.get("category") or "").strip() or local["category"]
        lang = str(data.get("lang") or "").strip() or local["lang"]
        db.update_enrichment(
            material_id,
            title=material["title"],
            summary=summary,
            keywords=keywords or local["keywords"],
            category=category,
            lang=lang,
            status="ready",
            mode="agent",
            error=None,
        )
    except Exception as error:  # noqa: BLE001
        db.update_enrichment(
            material_id,
            title=material["title"],
            summary=local["summary"],
            keywords=local["keywords"],
            category=local["category"],
            lang=local["lang"],
            status="ready",
            mode="local",
            error=f"智能体抽取失败，已回退本地规则：{error}",
        )


def format_video_time(seconds: float | None) -> str:
    total = max(0, round(float(seconds or 0)))
    return f"{total // 60:02d}:{total % 60:02d}"


def answer_question(
    question: str, matches: list[dict[str, Any]], language: str = "zh"
) -> dict[str, Any]:
    if not matches:
        return {
            "answer": retrieval.build_local_answer(question, matches),
            "mode": "local",
            "notice": "已入库资料与荆楚非遗名录中未检索到相关片段。可以换个问法，或补充资料后再试。",
        }

    local_answer = retrieval.build_local_answer(question, matches)
    if not config.LLM_CONFIGURED:
        return {
            "answer": local_answer,
            "mode": "local",
            "notice": "未配置大模型，当前返回本地检索摘录；在 .env 填写 LLM_API_KEY 后可生成智能解读。",
        }

    excerpts = []
    for index, match in enumerate(matches):
        start = match.get("startSec")
        position = f" · 视频 {format_video_time(start)}" if start is not None else ""
        category = f"（{match['category']}）" if match.get("category") else ""
        if match.get("sourceType") == "heritage":
            origin = f" · 非遗名录 · {match.get('region') or ''}"
            url = f"\n官方来源：{match.get('sourceUrl')}" if match.get("sourceUrl") else ""
        elif match.get("sourceType") == "site":
            origin = f" · 文化坐标 · {match.get('region') or ''}"
            url = ""
        else:
            origin = position
            url = ""
        excerpts.append(f"[{index + 1}] 来源《{match['title']}》{category}{origin}\n{match['text'][:900]}{url}")
    context = "\n\n".join(excerpts)
    language_name = LANGUAGE_NAMES.get(language, "简体中文")

    try:
        answer = llm.chat(
            [
                {
                    "role": "system",
                    "content": (
                        "你是荆楚非遗 AI 文化向导「楚楚」。请严格依据给定的资料片段回答，"
                        "不要编造资料中没有的事实。用 [1][2] 这样的编号标注引用来源。"
                        f"请使用{language_name}回答，语言自然、准确，面向文化学习者。"
                    ),
                },
                {
                    "role": "user",
                    "content": f"问题：{question}\n\n可用资料：\n{context}\n\n请给出回答，并在句末标注引用编号。",
                },
            ],
            temperature=0.3,
            max_tokens=1200,
        )
        return {"answer": answer, "mode": "agent"}
    except llm.LlmError as error:
        return {
            "answer": local_answer,
            "mode": "local",
            "notice": f"大模型调用失败，已回退本地检索：{error}",
        }
