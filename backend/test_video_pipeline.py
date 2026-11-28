"""视频处理子系统测试。

覆盖两部分：
1. 纯函数单元测试：字幕解析、分块、分章、章节元数据（确定性，无外部依赖）。
2. 端到端实测：用内置 ffmpeg 生成带内嵌字幕的 MP4，跑通
   process_video 全链路（probe → 抽字幕 → 分块 → 分章 → 入库），
   并校验视频资料在前端契约下的响应结构。

运行：.venv/bin/python -m pytest backend/test_video_pipeline.py -v
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from . import db, video

# 带分章提示词的中文字幕，足够切出多章
SRT_TEXT = """1
00:00:00,000 --> 00:00:04,000
荆楚非遗承载着长江中游数千年的文化记忆。

2
00:00:04,000 --> 00:00:09,000
从曾侯乙编钟的双音结构，到楚式漆器的朱黑配色。

3
00:00:09,000 --> 00:00:14,000
接下来，我们来看编钟的锻造与调音工艺。

4
00:00:14,000 --> 00:00:19,000
编钟是先秦礼乐文化的核心代表，一钟双音是其独特技艺。

5
00:00:19,000 --> 00:00:24,000
下面再看漆艺，髹漆与打磨需要数十道工序。

6
00:00:24,000 --> 00:00:29,000
楚式漆器以朱红与黑色相互映衬，形成浪漫神秘的美学。
"""

CHAPTER_REQUIRED = {"id", "material_id", "idx", "start_sec", "end_sec", "title", "summary", "points", "text"}


# ---------------------------------------------------------------- 纯函数

def test_parse_srt_basic():
    segments = video.parse_srt(SRT_TEXT)
    assert len(segments) == 6
    assert segments[0]["start"] == 0.0
    assert abs(segments[0]["end"] - 4.0) < 0.01
    assert "荆楚非遗" in segments[0]["text"]
    assert abs(segments[-1]["end"] - 29.0) < 0.01


def test_parse_srt_strips_font_tags():
    raw = "1\n00:00:01,000 --> 00:00:02,000\n<font face=\"Serif\">测试字幕</font>\n"
    segments = video.parse_srt(raw)
    assert segments[0]["text"] == "测试字幕"


def test_parse_srt_ignores_malformed_blocks():
    raw = "非字幕内容\n\n1\n00:00:01,000 --> 00:00:02,000\n有效内容\n"
    segments = video.parse_srt(raw)
    assert len(segments) == 1
    assert segments[0]["text"] == "有效内容"


def test_chunk_segments():
    # chunk_segments 会过滤合并后不足 20 字的碎片，用足够长的内容验证产出
    segments = [
        {"start": 0.0, "end": 4.0, "text": "第一句，这里提供足够长的文本内容，用于验证分块逻辑能够正确产出检索块。"},
        {"start": 4.0, "end": 9.0, "text": "第二句，继续补充文本，确保合并后的长度超过最小分块阈值，从而生成有效块。"},
    ]
    chunks = video.chunk_segments(segments, size=700)
    assert chunks, "应至少产生一个块"
    assert chunks[0]["start_sec"] == 0.0
    assert "第一句" in chunks[0]["text"]
    assert "第二句" in chunks[0]["text"]


def test_chunk_segments_filters_too_short():
    # 合并后不足 20 字的碎片应被过滤，不产出块
    segments = [{"start": 0.0, "end": 4.0, "text": "太短。"}]
    assert video.chunk_segments(segments, size=700) == []


def test_group_chapters_breaks_on_cues():
    # 提示词断章要求当前组已累计 >= 60 字，先累积足够长度再用提示词触发切分
    segments = [
        {"start": 0.0, "end": 4.0, "text": "开篇介绍荆楚非遗的整体背景与意义，从长江中游的深厚文化土壤说起，内容十分丰富。"},
        {"start": 4.0, "end": 9.0, "text": "荆楚地区的非遗项目种类丰富，涵盖礼乐、漆艺与民俗等多个门类，历史悠久。"},
        {"start": 9.0, "end": 14.0, "text": "接下来，我们进入编钟部分。"},
        {"start": 14.0, "end": 19.0, "text": "编钟是先秦礼乐文化的核心代表，一钟双音是其独特而精妙的技艺。"},
        {"start": 19.0, "end": 24.0, "text": "编钟的锻造与调音需要极高的工艺水准，是古代声学技术的杰出代表。"},
        {"start": 24.0, "end": 29.0, "text": "下面再看漆艺的工序。"},
    ]
    groups = video.group_chapters(segments)
    assert len(groups) >= 2, "累积足够长度后，提示词应切出多章"
    for group in groups:
        assert group["start"] < group["end"]
        assert len(group["text"].strip()) >= 8


def test_normalize_segments_fallback():
    # 无字幕分段时，按句子在时长内均分
    segments = video.normalize_segments([], "第一句。第二句。第三句。", duration=30.0)
    assert len(segments) == 3
    assert segments[0]["start"] == 0.0
    assert segments[-1]["end"] <= 30.0 + 0.01


def test_local_chapter_meta():
    group = {"start": 9.0, "end": 14.0, "text": "编钟是先秦礼乐文化的核心代表。一钟双音是其独特技艺。"}
    meta = video.local_chapter_meta(group, 0)
    assert meta["title"]
    assert "编钟" in meta["summary"]
    assert isinstance(meta["points"], list)


def test_format_time():
    assert video.format_time(0) == "00:00"
    assert video.format_time(65) == "01:05"
    assert video.format_time(3661) == "61:01"


# ---------------------------------------------------------------- 端到端

requires_ffmpeg = pytest.mark.skipif(not video.FFMPEG, reason="未找到 ffmpeg，跳过端到端视频测试")


def _make_mp4(directory: Path) -> Path:
    """用内置 ffmpeg 生成带内嵌字幕的测试 MP4。"""
    srt = directory / "sub.srt"
    srt.write_text(SRT_TEXT, encoding="utf-8")
    mp4 = directory / "test.mp4"
    subprocess.run(
        [
            video.FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", "color=c=black:s=160x120:r=10:d=30",
            "-i", str(srt),
            "-map", "0:v:0", "-map", "1:0",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:s", "mov_text",
            "-shortest", str(mp4),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert mp4.exists() and mp4.stat().st_size > 0
    return mp4


@pytest.fixture
def processed_video_material(tmp_path):
    """生成 MP4、入库、跑通 process_video，返回 material_id，结束后清理。"""
    if not video.FFMPEG:
        pytest.skip("未找到 ffmpeg，跳过端到端视频测试")
    mp4 = _make_mp4(tmp_path)
    material_id = db.insert_material(
        title="测试讲解视频",
        source_type="video",
        source_name=mp4.name,
        stored_path=str(mp4),
        sha256=None,
        size=mp4.stat().st_size,
        char_count=0,
        chunk_count=0,
        status="extracting",
    )
    try:
        video.process_video(material_id)
        yield material_id
    finally:
        db.delete_material(material_id)  # 会同时删除 stored_path
        shutil.rmtree(tmp_path, ignore_errors=True)


@requires_ffmpeg
def test_process_video_creates_chunks_and_chapters(processed_video_material: int):
    mid = processed_video_material
    chunks = db.get_chunks(mid)
    assert chunks, "视频应产出检索块"
    for chunk in chunks:
        assert {"id", "idx", "text", "char_count", "start_sec"} <= set(chunk)

    chapters = db.get_chapters_by_material(mid)
    assert chapters, "视频应切出章节"
    for chapter in chapters:
        assert CHAPTER_REQUIRED <= set(chapter)
        assert chapter["idx"] == chapters.index(chapter) or chapter["idx"] >= 0

    material = db.get_material(mid)
    assert material["chunk_count"] == len(chunks)
    assert material["duration_sec"] and material["duration_sec"] > 0


@requires_ffmpeg
def test_video_material_chapter_api_contract(processed_video_material: int):
    """视频资料经端到端处理后，其章节接口响应仍符合前端契约。"""
    from fastapi.testclient import TestClient

    from . import main

    client = TestClient(main.app)
    mid = processed_video_material

    # 单资料章节
    resp = client.get(f"/api/materials/{mid}/chapters")
    assert resp.status_code == 200
    body = resp.json()
    assert {"materialId", "title", "durationSec", "total", "items"} <= set(body)
    assert body["materialId"] == mid
    assert body["durationSec"] and body["durationSec"] > 0
    for chapter in body["items"]:
        assert CHAPTER_REQUIRED <= set(chapter)

    # 章节归档
    resp = client.get(f"/api/chapters?materialId={mid}")
    assert resp.status_code == 200
    archive = resp.json()
    assert {"total", "items", "limit", "offset"} <= set(archive)
    assert archive["total"] >= 1

    # 资料详情带章节
    resp = client.get(f"/api/materials/{mid}?chapters=1")
    assert resp.status_code == 200
    detail = resp.json()
    assert detail["chapters"], "详情应带章节"
    assert {"material_id", "idx", "start_sec", "end_sec", "title", "text"} <= set(detail["chapters"][0])
