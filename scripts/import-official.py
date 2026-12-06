#!/usr/bin/env python3
"""把官方非遗资料导入知识库（可重复执行）。

数据来源：`backend/seed/heritage.json` 里每条项目的 `sourceUrl`
（中国非物质文化遗产网 · 国家级非遗代表性项目名录详情页）。

用法：
    python scripts/import-official.py                      # 导入全部 145 项
    python scripts/import-official.py --limit 20           # 只导入前 20 项
    python scripts/import-official.py --dry-run            # 只打印将要导入的 URL
    python scripts/import-official.py --base http://127.0.0.1:8000/api

特性：
- 按 `source_name`（即原始 URL）去重，重复执行不会产生副本
- 失败不中断，最后汇总失败清单
- 只依赖标准库，无需额外安装

注意：导入后后端会异步做摘要/关键词抽取；若未配置 LLM 则自动用本地算法，
不影响检索与问答可用性。
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "backend" / "seed" / "heritage.json"


def api(base: str, path: str, payload: dict | None = None, *, timeout: int = 90):
    request = urllib.request.Request(base + path, method="POST" if payload is not None else "GET")
    if payload is not None:
        request.add_header("content-type", "application/json")
        request.data = json.dumps(payload).encode("utf-8")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


def existing_sources(base: str) -> set[str]:
    sources: set[str] = set()
    offset = 0
    while True:
        page = api(base, f"/materials?limit=100&offset={offset}")
        for item in page.get("items", []):
            sources.add(item.get("source_name") or "")
        offset += 100
        if offset >= page.get("total", 0):
            break
    return sources


def main() -> int:
    parser = argparse.ArgumentParser(description="导入官方非遗资料到知识库")
    parser.add_argument("--base", default="http://127.0.0.1:8000/api", help="后端 API 根地址")
    parser.add_argument("--limit", type=int, default=0, help="最多导入多少项（0 表示全部）")
    parser.add_argument("--dry-run", action="store_true", help="只打印，不实际导入")
    args = parser.parse_args()

    if not SEED.exists():
        print(f"找不到种子文件：{SEED}", file=sys.stderr)
        return 1

    items = json.loads(SEED.read_text(encoding="utf-8")).get("items", [])
    targets = []
    for item in items:
        url = item.get("sourceUrl") or item.get("source_url")
        if url:
            targets.append((item["slug"], item["name"], url))
    if args.limit:
        targets = targets[: args.limit]

    print(f"候选 {len(targets)} 项，后端 {args.base}")

    if args.dry_run:
        for slug, name, url in targets:
            print(f"  {slug:12s} {name[:28]:30s} {url}")
        return 0

    try:
        have = existing_sources(args.base)
    except (urllib.error.URLError, OSError) as error:
        print(f"无法连接后端：{error}", file=sys.stderr)
        return 1

    ok = skipped = 0
    failed: list[tuple[str, str]] = []
    for index, (slug, name, url) in enumerate(targets, 1):
        if url in have:
            skipped += 1
            continue
        try:
            result = api(args.base, "/materials/url", {"url": url})
            have.add(url)
            ok += 1
            print(f"[{index}/{len(targets)}] OK  {name[:24]:26s} {result.get('characters', 0):6d} 字 {result.get('chunks', 0):2d} 块")
        except urllib.error.HTTPError as error:
            failed.append((slug, f"HTTP {error.code}"))
            print(f"[{index}/{len(targets)}] ERR {slug} HTTP {error.code}")
        except Exception as error:  # noqa: BLE001
            failed.append((slug, str(error)[:80]))
            print(f"[{index}/{len(targets)}] ERR {slug} {error}")
        time.sleep(0.25)

    print(f"\n完成：导入 {ok} 条，跳过已存在 {skipped} 条，失败 {len(failed)} 条")
    for slug, reason in failed:
        print(f"  失败 {slug}: {reason}")
    return 0 if not failed else 2


if __name__ == "__main__":
    raise SystemExit(main())
