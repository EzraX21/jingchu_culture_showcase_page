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


SYNONYMS: dict[str, list[str]] = {
    "编钟": ["曾侯乙", "青铜", "礼乐", "双音", "钟"],
    "汉绣": ["刺绣", "针法", "武汉", "楚绣", "铺压织锁扣盘套"],
    "漆器": ["楚式", "髹饰", "大漆", "耳杯", "漆艺"],
    "青瓷": ["瓷", "釉", "莲瓣", "窑"],
    "端午": ["屈原", "秭归", "龙舟", "粽子", "习俗"],
    "黄梅戏": ["黄梅", "采茶", "戏曲", "唱腔"],
    "武当": ["武术", "道教", "宫观", "道乐"],
    "土家": ["摆手舞", "织锦", "西兰卡普", "撒叶儿嗬"],
    "艾灸": ["蕲春", "李时珍", "中医", "医药"],
    "砖茶": ["青砖茶", "羊楼洞", "万里茶道", "赤壁"],
    "花鼓": ["荆州", "戏曲", "唱腔"],
    "皮影": ["云梦", "影戏", "雕刻"],
}


def expand_query(question: str) -> set[str]:
    """在 bigram 基础上加入少量领域同义词，提升口语提问的召回。"""
    terms = tokenize(question)
    for key, values in SYNONYMS.items():
        if key in question:
            for value in values:
                terms.update(tokenize(value))
    return terms


def _term_counts(text: str, terms: set[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for term in terms:
        count = text.count(term)
        if count:
            counts[term] = count
    return counts


DOMAIN_TERMS = (
    "非遗", "非物质", "文化", "遗产", "汉绣", "编钟", "漆器", "青瓷", "端午", "屈原",
    "黄梅", "武当", "土家", "艾灸", "砖茶", "花鼓", "皮影", "剪纸", "年画", "织锦",
    "技艺", "传承", "博物馆", "传习", "景区", "荆州", "武汉", "湖北", "荆楚",
)
OFF_TOPIC_TERMS = (
    "天气", "气温", "下雨", "几点", "现在时间", "写诗", "笑话", "股票", "彩票",
    "新闻", "汇率", "航班", "酒店价格", "导航路线",
)


def is_off_topic(question: str) -> bool:
    """明显的生活服务/闲聊问题直接拒答，避免“今天”这类词误命中非遗文本。"""
    if any(term in question for term in DOMAIN_TERMS):
        return False
    return any(term in question for term in OFF_TOPIC_TERMS)


def retrieve(question: str, pool: list[dict[str, Any]], *, top_k: int = 6) -> list[dict[str, Any]]:
    """BM25 检索：标题/名录名加权，并对非遗名录做轻量优先级。

    比原先的“命中词数 / 长度惩罚”更稳定：长文档不会因为长度被过度惩罚，
    生僻词（IDF 高）会获得更高权重。
    """
    query_terms = expand_query(question)
    if not query_terms or not pool:
        return []

    prepared: list[tuple[dict[str, Any], str, str, dict[str, int], int]] = []
    for chunk in pool:
        text = str(chunk.get("text") or "")
        title = str(chunk.get("title") or "")
        counts = _term_counts(text, query_terms)
        prepared.append((chunk, text, title, counts, max(1, len(text))))

    total = len(prepared)
    avg_len = sum(item[4] for item in prepared) / total
    df = {
        term: sum(1 for item in prepared if term in item[3])
        for term in query_terms
    }
    k1, b = 1.35, 0.72
    ranked: list[tuple[float, dict[str, Any]]] = []
    for chunk, text, title, counts, length in prepared:
        if not counts:
            continue
        score = 0.0
        for term, tf in counts.items():
            n = df.get(term, 0)
            if not n:
                continue
            idf = math.log(1 + (total - n + 0.5) / (n + 0.5))
            score += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * length / avg_len))
        title_terms = tokenize(title)
        title_hits = len(query_terms & title_terms)
        if title_hits:
            score += title_hits * 1.8
        if title and title in question:
            score += 4.0
        if chunk.get("source_type") == "heritage":
            # 名录是平台的“可信底座”，同分时优先展示；不做压倒性加权。
            score *= 1.08
        if score > 0.08:
            ranked.append((score, chunk))
    ranked.sort(key=lambda item: item[0], reverse=True)
    results = []
    for score, chunk in ranked[:top_k]:
        results.append(
            {
                "chunkId": chunk["chunk_id"],
                "materialId": int(chunk.get("material_id") or 0),
                "chunkIndex": int(chunk.get("idx") or 0),
                "title": chunk["title"],
                "category": chunk.get("category"),
                "startSec": chunk.get("start_sec"),
                "text": chunk["text"],
                "score": round(score, 3),
                "sourceType": chunk.get("source_type") or "material",
                "heritageId": chunk.get("heritage_id"),
                "siteId": chunk.get("site_id"),
                "sourceUrl": chunk.get("source_url"),
                "region": chunk.get("region"),
            }
        )
    return results


def confidence(question: str, matches: list[dict[str, Any]]) -> float:
    """粗略置信度：查询词覆盖率 + 是否命中标题，用于前端提示“依据不足”。"""
    if not matches:
        return 0.0
    query_terms = expand_query(question)
    if not query_terms:
        return 0.0
    top = matches[0]
    top_terms = tokenize(str(top.get("text") or "") + " " + str(top.get("title") or ""))
    coverage = len(query_terms & top_terms) / max(1, len(query_terms))
    title_hit = 1.0 if str(top.get("title") or "") in question else 0.0
    return round(min(1.0, coverage * 0.72 + title_hit * 0.28), 3)


def _split_sentences(text: str) -> list[str]:
    return [sentence.strip() for sentence in re.split(r"(?<=[。！？!?；;\n])", text) if len(sentence.strip()) >= 12]


def build_local_answer(question: str, matches: list[dict[str, Any]]) -> str:
    if not matches:
        return "已入库资料与荆楚非遗名录中暂未检索到与该问题直接相关的内容。可以换个问法，或补充上传相关 Word、Excel、PDF、网页资料后再试。"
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
    return "根据已入库资料与荆楚非遗名录整理：\n" + "\n".join(picked) + "\n\n以上为检索摘录，配置大模型后可生成更连贯的解读。"


def to_citations(matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    citations = []
    for index, match in enumerate(matches):
        source_type = match.get("sourceType") or "material"
        heritage_id = match.get("heritageId")
        site_id = match.get("siteId")
        key = (
            f"heritage-{heritage_id}"
            if heritage_id
            else f"site-{site_id}"
            if site_id
            else f"{match['materialId']}-{match['chunkIndex']}"
        )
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
                "snippet": re.sub(r"\s+", " ", match["text"][:180]),
                "sourceType": source_type,
                "heritageId": heritage_id,
                "siteId": site_id,
                "sourceUrl": match.get("sourceUrl"),
                "region": match.get("region"),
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
