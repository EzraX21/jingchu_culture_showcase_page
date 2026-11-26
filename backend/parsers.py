"""资料解析：Word / Excel / PDF / HTML / 文本 / URL。"""

from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Any

import httpx

MAX_EXCEL_ROWS = 4000


def clean_text(value: Any) -> str:
    text = str(value or "")
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_docx(buffer: bytes) -> str:
    import docx

    document = docx.Document(io.BytesIO(buffer))
    blocks = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                blocks.append(" | ".join(cells))
    return "\n".join(blocks)


def parse_pdf(buffer: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(buffer))
    pages: list[str] = []
    for page in reader.pages[:400]:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")
    return "\n\n".join(pages)


def _parse_xlsx(buffer: bytes) -> str:
    from openpyxl import load_workbook

    workbook = load_workbook(io.BytesIO(buffer), read_only=True, data_only=True)
    blocks: list[str] = []
    try:
        for sheet in workbook.worksheets:
            lines: list[str] = []
            for row in sheet.iter_rows(values_only=True):
                cells = [str(cell).strip() for cell in row if cell is not None and str(cell).strip()]
                if cells:
                    lines.append(" | ".join(cells))
                if len(lines) >= MAX_EXCEL_ROWS:
                    break
            if lines:
                blocks.append(f"# 工作表：{sheet.title}\n" + "\n".join(lines))
    finally:
        workbook.close()
    return "\n\n".join(blocks)


def _parse_xls(buffer: bytes) -> str:
    import xlrd

    book = xlrd.open_workbook(file_contents=buffer)
    blocks: list[str] = []
    for sheet in book.sheets():
        lines: list[str] = []
        for row_index in range(min(sheet.nrows, MAX_EXCEL_ROWS)):
            cells = [str(value).strip() for value in sheet.row_values(row_index) if str(value).strip()]
            if cells:
                lines.append(" | ".join(cells))
        if lines:
            blocks.append(f"# 工作表：{sheet.name}\n" + "\n".join(lines))
    return "\n\n".join(blocks)


def parse_html(html: str) -> tuple[str, str]:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    title = ""
    if soup.title and soup.title.string:
        title = soup.title.string.strip()
    if not title:
        heading = soup.find("h1")
        if heading:
            title = heading.get_text(strip=True)
    for tag in soup(["script", "style", "noscript", "svg", "iframe", "nav", "footer", "header"]):
        tag.decompose()
    body = soup.body or soup
    return body.get_text("\n", strip=True), title


def parse_buffer(buffer: bytes, original_name: str, mime: str = "") -> dict[str, str]:
    extension = Path(original_name).suffix.lower()
    base_name = Path(original_name).stem.strip()

    if extension == ".doc":
        raise ValueError("暂不支持旧版 .doc 二进制格式，请在 Word 中另存为 .docx 后上传")
    if extension == ".docx":
        return {"type": "docx", "title": base_name, "text": clean_text(parse_docx(buffer))}
    if extension == ".pdf":
        return {"type": "pdf", "title": base_name, "text": clean_text(parse_pdf(buffer))}
    if extension == ".xlsx":
        return {"type": "xlsx", "title": base_name, "text": clean_text(f"# {base_name}\n{_parse_xlsx(buffer)}")}
    if extension == ".xls":
        return {"type": "xlsx", "title": base_name, "text": clean_text(f"# {base_name}\n{_parse_xls(buffer)}")}
    if extension in {".csv", ".txt", ".md"}:
        return {"type": extension[1:], "title": base_name, "text": clean_text(buffer.decode("utf-8-sig", errors="replace"))}
    if extension in {".html", ".htm"} or mime.startswith("text/html"):
        text, title = parse_html(buffer.decode("utf-8-sig", errors="replace"))
        return {"type": "html", "title": title or base_name, "text": clean_text(text)}
    raise ValueError(f"不支持的文件类型：{extension or mime or '未知'}")


def parse_url(url: str) -> dict[str, str]:
    try:
        target = httpx.URL(url)
    except Exception as error:  # noqa: BLE001
        raise ValueError("网址格式不正确，请填写完整的 http/https 地址") from error
    if target.scheme not in {"http", "https"}:
        raise ValueError("仅支持 http/https 网址")
    try:
        response = httpx.get(
            str(target),
            follow_redirects=True,
            timeout=20,
            headers={
                "user-agent": "Mozilla/5.0 (compatible; JingchuHeritageBot/1.0; +http://localhost)",
                "accept": "text/html,application/xhtml+xml",
            },
        )
    except httpx.TimeoutException as error:
        raise ValueError("抓取失败：请求超时（20 秒）") from error
    except httpx.HTTPError as error:
        raise ValueError("抓取失败：无法连接目标站点，可能是网络受限或站点拒绝访问") from error
    if response.status_code >= 400:
        raise ValueError(f"抓取失败，目标站点返回 {response.status_code}")

    content_type = response.headers.get("content-type", "")
    if "application/pdf" in content_type:
        return {
            "type": "url",
            "sourceName": str(target),
            "title": target.host,
            "text": clean_text(parse_pdf(response.content)),
        }
    text, title = parse_html(response.text)
    return {"type": "url", "sourceName": str(target), "title": title or str(target), "text": clean_text(text)}


def chunk_text(text: str, *, size: int = 700, overlap: int = 80) -> list[str]:
    normalized = clean_text(text)
    if not normalized:
        return []
    paragraphs = re.split(r"\n{2,}|\n", normalized)
    chunks: list[str] = []
    buffer = ""

    def push_buffer() -> None:
        nonlocal buffer
        value = buffer.strip()
        if value:
            chunks.append(value)
        buffer = ""

    for paragraph in paragraphs:
        line = paragraph.strip()
        if not line:
            continue
        if len(line) > size:
            if buffer:
                push_buffer()
            sentences = re.split(r"(?<=[。！？!?；;.])", line)
            sentence_buffer = ""
            for sentence in sentences:
                if len(sentence_buffer + sentence) > size and sentence_buffer:
                    chunks.append(sentence_buffer.strip())
                    sentence_buffer = sentence_buffer[-overlap:] + sentence
                else:
                    sentence_buffer += sentence
            if sentence_buffer.strip():
                chunks.append(sentence_buffer.strip())
            continue
        if len(buffer + "\n" + line) > size and buffer:
            chunks.append(buffer.strip())
            buffer = buffer[-overlap:] + "\n" + line
        else:
            buffer += ("\n" if buffer else "") + line
    push_buffer()
    return [chunk.strip() for chunk in chunks if len(chunk.strip()) > 20]
