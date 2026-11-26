"""中文 bigram 检索与本地摘录式回答。"""

from __future__ import annotations

import math
import re
from typing import Any

STOPWORDS = {
    "我们", "他们", "可以", "这个", "那个", "以及", "但是", "因为", "所以", "如果", "并且",
    "进行", "通过", "具有", "一个", "一种", "的是", "了", "的", "和", "与", "在", "是", "有",
    "为", "对", "从", "到", "及", "等", "中",
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "have", "has",
    "not", "but", "you", "our",
}


def tokenize(text: str) -> set[str]:
    normalized = str(text or "").lower()
    terms: set[str] = set()
    for run in re.findall(r"[\u4e00-\u9fff]+", normalized):
        if len(run) == 1:
            terms.add(run)
            continue
        for index in range(len(run) - 1):
            bigram = run[index : index + 2]
            if bigram not in STOPWORDS:
                terms.add(bigram)
    for word in re.findall(r"[a-z][a-z0-9-]{1,}", normalized):
        if word not in STOPWORDS:
            terms.add(word)
    return terms


def _score_chunk(query_terms: set[str], chunk: dict[str, Any]) -> float:
    if not query_terms:
        return 0.0
    text = str(chunk.get("text") or "")
    chunk_terms = tokenize(text)
    matched = 0.0
    for term in query_terms:
        if term in chunk_terms:
            matched += 1.4 if len(term) > 2 else 1.0
    if not matched:
        return 0.0
    title_terms = tokenize(str(chunk.get("title") or ""))
    title_bonus = sum(0.6 for term in query_terms if term in title_terms)
    length_penalty = math.sqrt(max(len(text), 120) / 400)
    return (matched + title_bonus) / length_penalty


def retrieve(question: str, pool: list[dict[str, Any]], *, top_k: int = 6) -> list[dict[str, Any]]:
    query_terms = tokenize(question)
    ranked = []
    for chunk in pool:
        score = _score_chunk(query_terms, chunk)
        if score > 0:
            ranked.append((score, chunk))
    ranked.sort(key=lambda item: item[0], reverse=True)
    results = []
    for score, chunk in ranked[:top_k]:
        results.append(
            {
                "chunkId": chunk["chunk_id"],
                "materialId": chunk["material_id"],
                "chunkIndex": chunk["idx"],
                "title": chunk["title"],
                "category": chunk["category"],
                "startSec": chunk.get("start_sec"),
                "text": chunk["text"],
                "score": round(score, 3),
            }
        )
    return results


def _split_sentences(text: str) -> list[str]:
    return [sentence.strip() for sentence in re.split(r"(?<=[。！？!?；;\n])", text) if len(sentence.strip()) >= 12]


def build_local_answer(question: str, matches: list[dict[str, Any]]) -> str:
    if not matches:
        return "已入库资料中暂未检索到与该问题直接相关的内容。请补充上传相关 Word、Excel、PDF 或网页资料后再试。"
    query_terms = tokenize(question)
    picked: list[str] = []
    for index, match in enumerate(matches[:3]):
        sentences = _split_sentences(match["text"])
        scored = []
        for sentence in sentences:
            terms = tokenize(sentence)
            overlap = len(query_terms & terms)
            scored.append((overlap, sentence))
        scored.sort(key=lambda item: item[0], reverse=True)
        best = [item[1] for item in scored[:2]]
        content = "".join(best) if best else match["text"][:160]
        suffix = "" if content.endswith("。") else "。"
        picked.append(f"{content}{suffix}[{index + 1}]")
    return "根据已入库资料整理：\n" + "\n".join(picked) + "\n\n以上为检索摘录，配置大模型后可生成更连贯的解读。"


def to_citations(matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    citations = []
    for index, match in enumerate(matches):
        key = f"{match['materialId']}-{match['chunkIndex']}"
        if key in seen:
            continue
        seen.add(key)
        citations.append(
            {
                "index": index + 1,
                "materialId": match["materialId"],
                "chunkIndex": match["chunkIndex"],
                "title": match["title"],
                "startSec": match.get("startSec"),
                "snippet": re.sub(r"\s+", " ", match["text"][:160]),
            }
        )
    return citations


CATEGORY_RULES = [
    ("陶瓷技艺", ["青瓷", "瓷", "陶", "釉", "窑"]),
    ("礼乐文化", ["编钟", "礼乐", "青铜", "乐器"]),
    ("漆艺", ["漆", "髹", "耳杯"]),
    ("刺绣织造", ["刺绣", "汉绣", "织", "纹样"]),
    ("民俗节庆", ["民俗", "节庆", "非遗", "传承人"]),
    ("学术研究", ["研究", "论文", "文献", "综述", "数据"]),
]


def guess_category(text: str) -> str:
    best_name, best_hits = "综合资料", 0
    for name, keywords in CATEGORY_RULES:
        hits = sum(1 for keyword in keywords if keyword in text)
        if hits > best_hits:
            best_name, best_hits = name, hits
    return best_name


def guess_language(text: str) -> str:
    sample = text[:2000]
    cjk = len(re.findall(r"[\u4e00-\u9fff]", sample))
    latin = len(re.findall(r"[a-zA-Z]", sample))
    if cjk > latin * 0.3:
        return "zh"
    if re.search(r"[ぁ-んァ-ン]", sample):
        return "ja"
    if re.search(r"[가-힣]", sample):
        return "ko"
    return "en"


def local_keywords(text: str, limit: int = 6) -> list[str]:
    counts: dict[str, int] = {}
    for run in re.findall(r"[\u4e00-\u9fff]{2,}", text)[:800]:
        for index in range(len(run) - 1):
            gram = run[index : index + 2]
            if gram in STOPWORDS:
                continue
            counts[gram] = counts.get(gram, 0) + 1
    ranked = sorted(((count, term) for term, count in counts.items() if count > 2), reverse=True)
    return [term for _, term in ranked[:limit]]
