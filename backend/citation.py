"""学术引用导出：把名录条目格式化为可粘贴的引用。

支持 APA 7 / Chicago / BibTeX。字段全部来自官方档案（来源名、来源链接、
核验日期、批次、编号），不虚构作者或出版信息。
"""

from __future__ import annotations

import time
from typing import Any

STYLES = ("apa", "chicago", "bibtex", "ris")


def _accessed() -> str:
    return time.strftime("%Y-%m-%d", time.gmtime())


def format_citation(item: dict[str, Any], style: str = "apa") -> dict[str, Any]:
    style = (style or "apa").lower()
    if style not in STYLES:
        style = "apa"

    name = item.get("name") or ""
    url = item.get("sourceUrl") or item.get("source_url") or ""
    source = item.get("sourceName") or item.get("source_name") or "中国非物质文化遗产网"
    verified = (item.get("verifiedAt") or item.get("verified_at") or "")[:10]
    batch = item.get("batch") or ""
    code = item.get("code") or ""
    region = item.get("region") or ""
    accessed = _accessed()

    if style == "apa":
        text = (
            f"{source}. ({verified[:4] or 'n.d.'}). {name} "
            f"[国家级非物质文化遗产代表性项目{'，' + batch if batch else ''}]. "
            f"{url} (访问于 {accessed})"
        )
    elif style == "chicago":
        text = (
            f'{source}. "{name}." '
            f"Accessed {accessed}. {url}."
        )
    elif style == "bibtex":
        key = (item.get("slug") or "ich").replace("-", "_")
        fields = [
            f"  title = {{{name}}}",
            f"  author = {{{{{source}}}}}",
            f"  year = {{{(verified[:4] or 'n.d.')}}}",
        ]
        if batch:
            fields.append(f"  note = {{国家级非物质文化遗产代表性项目，{batch}}}")
        if code:
            fields.append(f"  number = {{{code}}}")
        if region:
            fields.append(f"  address = {{{region}}}")
        if url:
            fields.append(f"  url = {{{url}}}")
        fields.append(f"  urldate = {{{accessed}}}")
        text = "@misc{" + key + ",\n" + ",\n".join(fields) + "\n}"
    else:  # ris
        lines = [
            "TY  - GEN",
            f"TI  - {name}",
            f"AU  - {source}",
            f"PY  - {verified[:4] or 'n.d.'}",
        ]
        if batch:
            lines.append(f"KW  - {batch}")
        if region:
            lines.append(f"CY  - {region}")
        if url:
            lines.append(f"UR  - {url}")
        lines.append(f"Y2  - {accessed}")
        lines.append("ER  - ")
        text = "\n".join(lines)

    return {
        "style": style,
        "text": text,
        "slug": item.get("slug"),
        "name": name,
        "sourceName": source,
        "sourceUrl": url,
        "verifiedAt": verified or None,
        "accessedAt": accessed,
        "styles": list(STYLES),
    }
