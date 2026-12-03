"""名录增强检索的离线评测。

运行：.venv/bin/python -m backend.eval_retrieval
输出：每个问题的命中情况 + Hit@5 / MRR / 拒答准确率。

评测只覆盖检索层，不调用大模型；适合在改 chunk、同义词或排序后做回归。
"""

from __future__ import annotations

import json
from typing import Any

from . import db, heritage, retrieval

CASES: list[dict[str, Any]] = [
    {"q": "荆楚非遗有哪些代表性项目？", "expect": ["荆楚非遗名录总览"], "kind": "overview"},
    {"q": "汉绣有哪些针法？", "expect": ["汉绣"]},
    {"q": "楚式漆器髹饰技艺有什么特色？", "expect": ["漆器"]},
    {"q": "青铜编钟是怎么制作的？", "expect": ["编钟"]},
    {"q": "屈原故里端午习俗", "expect": ["端午"]},
    {"q": "黄梅戏的唱腔特点", "expect": ["黄梅戏"]},
    {"q": "武当武术", "expect": ["武当武术"]},
    {"q": "蕲春艾灸疗法", "expect": ["艾灸"]},
    {"q": "赵李桥砖茶制作技艺", "expect": ["砖茶"]},
    {"q": "黄梅挑花", "expect": ["挑花"]},
    {"q": "阳新布贴", "expect": ["布贴"]},
    {"q": "老河口木版年画", "expect": ["年画"]},
    {"q": "孝感雕花剪纸", "expect": ["剪纸"]},
    {"q": "土家族摆手舞", "expect": ["摆手舞"]},
    {"q": "长阳撒叶儿嗬", "expect": ["撒叶儿嗬"]},
    {"q": "荆州花鼓戏", "expect": ["花鼓"]},
    {"q": "汉剧", "expect": ["汉剧"]},
    {"q": "湖北大鼓", "expect": ["大鼓"]},
    {"q": "董永传说", "expect": ["董永"]},
    {"q": "湖北省博物馆在哪里？", "expect": ["湖北省博物馆"], "kind": "site"},
    {"q": "武汉有哪些文化坐标？", "expect": ["武汉市", "武汉"], "kind": "site"},
    {"q": "今天天气怎么样？", "refuse": True},
    {"q": "帮我写一首诗", "refuse": True},
    {"q": "股票行情如何？", "refuse": True},
    {"q": "帮我查一下航班", "refuse": True},
]

SITE_HINTS = ("在哪", "地址", "博物馆", "传习", "景区", "地图", "路线", "导航", "坐标")
OVERVIEW_HINTS = ("有哪些", "哪些", "名录", "代表性", "总览", "多少项", "概况")


def build_pool(question: str) -> list[dict[str, Any]]:
    pool = db.get_retrieval_pool()
    pool += heritage.retrieval_documents()
    if any(term in question for term in SITE_HINTS):
        pool += heritage.site_documents()
    if any(term in question for term in OVERVIEW_HINTS):
        pool.append(heritage.overview_document())
    return pool


def run() -> dict[str, Any]:
    hits = 0
    reciprocal = 0.0
    refusals_ok = 0
    details = []
    for case in CASES:
        question = case["q"]
        if retrieval.is_off_topic(question):
            matches = []
            confidence = 0.0
        else:
            matches = retrieval.retrieve(question, build_pool(question), top_k=5)
            confidence = retrieval.confidence(question, matches)
            if confidence < 0.18:
                matches = []
                confidence = 0.0
        if case.get("refuse"):
            ok = not matches
            refusals_ok += int(ok)
            details.append({"q": question, "hit": ok, "refused": ok, "confidence": confidence})
            continue
        titles = [match["title"] for match in matches]
        rank = next(
            (index + 1 for index, title in enumerate(titles) if any(word in title for word in case["expect"])),
            0,
        )
        hit = rank > 0
        hits += int(hit)
        reciprocal += 1 / rank if rank else 0.0
        details.append({"q": question, "hit": hit, "rank": rank, "titles": titles[:3], "confidence": confidence})

    answerable = len(CASES) - sum(1 for case in CASES if case.get("refuse"))
    refusals = len(CASES) - answerable
    return {
        "cases": len(CASES),
        "answerable": answerable,
        "hit_at_5": round(hits / answerable, 3),
        "mrr": round(reciprocal / answerable, 3),
        "refusal_accuracy": round(refusals_ok / refusals, 3),
        "details": details,
    }


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
