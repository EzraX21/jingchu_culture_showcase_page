"""MP4 处理：ffmpeg 抽音轨 / 字幕兜底 / ASR 转写 / 自动分章。"""

from __future__ import annotations

import json
import os
import queue
import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any

from . import agent, config, db, llm

PART_SECONDS = 600
MAX_CHAPTERS_FOR_AGENT = 16
CHAPTER_CUES = re.compile(
    r"^(第[一二三四五六七八九十百]+[章节部分讲]|接下来|下面|首先|其次|再次|最后|另外|另一个|说到|讲到|我们来看|我们再看)"
)

_queue: "queue.Queue[int]" = queue.Queue()
_pending: set[int] = set()
_lock = threading.RLock()
_started = False


def _find_binary(name: str) -> str | None:
    env_path = os.getenv(f"{name.upper()}_PATH")
    if env_path and Path(env_path).exists():
        return env_path
    found = shutil.which(name)
    if found:
        return found
    installer = "ffmpeg" if name == "ffmpeg" else "ffprobe"
    base = config.ROOT / "node_modules" / f"@{installer}-installer"
    if base.exists():
        for candidate in sorted(base.glob(f"*/{name}*")):
            if candidate.is_file() and candidate.suffix.lower() in {".exe", ""}:
                return str(candidate)
    return None


FFMPEG = _find_binary("ffmpeg")
FFPROBE = _find_binary("ffprobe")


def start_workers() -> None:
    global _started
    with _lock:
        if _started:
            return
        _started = True
        threading.Thread(target=_drain, daemon=True, name="video-worker").start()


def enqueue_video(material_id: int) -> None:
    start_workers()
    with _lock:
        if material_id in _pending:
            return
        _pending.add(material_id)
        _queue.put(material_id)


def video_queue_size() -> int:
    with _lock:
        return len(_pending)


def _drain() -> None:
    while True:
        material_id = _queue.get()
        try:
            process_video(material_id)
        except Exception as error:  # noqa: BLE001
            db.update_material_progress(material_id, status="error", error=str(error)[:400])
            print(f"[video] #{material_id} 失败：{error}")
        finally:
            with _lock:
                _pending.discard(material_id)
            _queue.task_done()


def run(binary: str | None, args: list[str], *, timeout: int = 180) -> subprocess.CompletedProcess:
    if not binary:
        raise RuntimeError("未找到 ffmpeg/ffprobe，请安装 ffmpeg 或重新执行 npm install")
    try:
        return subprocess.run(
            [binary, *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError("ffmpeg 处理超时") from error
    except OSError as error:
        raise RuntimeError(f"无法执行 {Path(binary).name}：{error}") from error


def probe(file_path: str) -> dict[str, Any]:
    result = run(
        FFPROBE,
        ["-v", "error", "-print_format", "json", "-show_format", "-show_streams", file_path],
        timeout=60,
    )
    if result.returncode != 0:
        raise RuntimeError(f"无法读取视频信息：{result.stderr[-200:].strip() or '文件可能已损坏'}")
    data = json.loads(result.stdout or "{}")
    streams = data.get("streams") or []
    return {
        "duration": float((data.get("format") or {}).get("duration") or 0),
        "audio_streams": [stream for stream in streams if stream.get("codec_type") == "audio"],
        "subtitle_streams": [stream for stream in streams if stream.get("codec_type") == "subtitle"],
    }


def _parse_timecode(value: str) -> float:
    match = re.search(r"(\d+):(\d{1,2}):(\d{1,2})[,.](\d{1,3})", value)
    if not match:
        return 0.0
    return (
        int(match.group(1)) * 3600
        + int(match.group(2)) * 60
        + int(match.group(3))
        + float(f"0.{match.group(4)}")
    )


def parse_srt(raw: str) -> list[dict[str, Any]]:
    segments = []
    for block in re.split(r"\n{2,}", raw.replace("\r", "")):
        lines = [line.strip() for line in block.split("\n") if line.strip()]
        time_index = next((index for index, line in enumerate(lines) if "-->" in line), -1)
        if time_index < 0:
            continue
        start_raw, end_raw = [item.strip() for item in lines[time_index].split("-->", 1)]
        text = re.sub(r"<[^>]+>", "", " ".join(lines[time_index + 1 :])).strip()
        if not text:
            continue
        segments.append(
            {"start": _parse_timecode(start_raw), "end": _parse_timecode(end_raw), "text": text}
        )
    return segments


def extract_subtitles(input_path: str) -> list[dict[str, Any]]:
    result = run(
        FFMPEG,
        ["-v", "error", "-i", input_path, "-map", "0:s:0", "-c:s", "srt", "-f", "srt", "pipe:1"],
        timeout=120,
    )
    if result.returncode != 0 or not result.stdout.strip():
        return []
    return parse_srt(result.stdout)


def split_audio(audio_path: str, tmp_dir: str, duration: float) -> list[str]:
    if not duration or duration <= PART_SECONDS:
        return [audio_path]
    result = run(
        FFMPEG,
        [
            "-y",
            "-i",
            audio_path,
            "-f",
            "segment",
            "-segment_time",
            str(PART_SECONDS),
            "-c",
            "copy",
            str(Path(tmp_dir) / "part-%03d.mp3"),
        ],
        timeout=600,
    )
    if result.returncode != 0:
        raise RuntimeError(f"音频分片失败：{result.stderr[-200:].strip()}")
    parts = sorted(
        path
        for path in Path(tmp_dir).iterdir()
        if path.name.startswith("part-") and path.suffix == ".mp3"
    )
    return [str(path) for path in parts] or [audio_path]


def normalize_segments(segments: list[dict[str, Any]], text: str, duration: float) -> list[dict[str, Any]]:
    if segments:
        return segments
    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[。！？!?；;\n])", text)
        if sentence.strip()
    ]
    if not sentences:
        return []
    total_chars = sum(len(sentence) for sentence in sentences) or 1
    cursor = 0.0
    normalized = []
    for sentence in sentences:
        span = (len(sentence) / total_chars) * duration if duration else 0.0
        normalized.append({"start": cursor, "end": cursor + span, "text": sentence})
        cursor += span
    return normalized


def chunk_segments(segments: list[dict[str, Any]], size: int = 700) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    def push() -> None:
        nonlocal current
        if not current:
            return
        text = current["text"].strip()
        if len(text) > 20:
            chunks.append({"text": text, "start_sec": current["start"]})
        current = None

    for segment in segments:
        if not current:
            current = {"text": "", "start": segment["start"]}
        if current["text"] and len(current["text"]) + len(segment["text"]) > size:
            push()
        if not current:
            current = {"text": "", "start": segment["start"]}
        current["text"] += segment["text"]
    push()
    return chunks


def group_chapters(
    segments: list[dict[str, Any]],
    *,
    max_duration: float = 120,
    max_chars: int = 900,
    pause_gap: float = 2.5,
) -> list[dict[str, Any]]:
    groups: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for segment in segments:
        text = segment.get("text") or ""
        if not text:
            continue
        gap = segment["start"] - current["end"] if current else 0
        cue_break = bool(current and len(current["text"]) >= 60 and CHAPTER_CUES.match(text))
        too_long = bool(
            current
            and (
                gap >= pause_gap
                or cue_break
                or segment["end"] - current["start"] > max_duration
                or len(current["text"]) + len(text) > max_chars
            )
        )
        if too_long:
            if current["text"].strip():
                groups.append(current)
            current = None
        if not current:
            current = {"start": segment["start"], "end": segment["end"], "text": text}
        else:
            current["end"] = segment["end"]
            current["text"] += text
    if current and current["text"].strip():
        groups.append(current)
    return [group for group in groups if len(group["text"].strip()) >= 8]


def local_chapter_meta(group: dict[str, Any], index: int) -> dict[str, Any]:
    text = re.sub(r"\s+", " ", group["text"]).strip()
    sentences = [item.strip() for item in re.split(r"(?<=[。！？!?；;])", text) if item.strip()]
    first = sentences[0] if sentences else text
    title = re.sub(r"[，,、；;：:\s]+$", "", first)[:24] or f"第 {index + 1} 节"
    summary = text[:120] + ("…" if len(text) > 120 else "")
    points = [
        sentence
        for sentence in sentences
        if len(sentence) <= 80
        and re.search(
            r"是指|指的是|包括|分为|特点|代表|源于|始于|又称|被誉为|主要用于|作用是|标志着|核心是|关键是",
            sentence,
        )
    ][:3]
    return {"title": title, "summary": summary, "points": points or sentences[:2]}


def format_time(seconds: float) -> str:
    total = max(0, round(seconds))
    return f"{total // 60:02d}:{total % 60:02d}"


def refine_chapters(material: dict[str, Any], chapters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not config.LLM_CONFIGURED or not chapters:
        return chapters
    limited = chapters[:MAX_CHAPTERS_FOR_AGENT]
    lines = "\n\n".join(
        f"[{chapter['idx']}] {format_time(chapter['startSec'])}-{format_time(chapter['endSec'])}\n"
        f"原文：{chapter['text'][:320]}"
        for chapter in limited
    )
    try:
        raw = llm.chat(
            [
                {
                    "role": "system",
                    "content": (
                        "你是荆楚非遗视频资料整理智能体。下面是一段讲解视频按时间切出的章节。"
                        "请为每一章生成 title（中文标题，不超过18字）、summary（中文摘要，不超过60字）、"
                        "points（1-4条知识点数组，每条不超过40字，必须是原文明确出现的信息）。"
                        '只输出 JSON 对象：{"chapters":[{"idx":0,"title":"...","summary":"...","points":["..."]}]}。'
                        "不要编造原文没有的内容，保持 idx 与输入一致。"
                    ),
                },
                {"role": "user", "content": f"视频名称：{material['title']}\n\n章节：\n{lines}"},
            ],
            json_mode=True,
            temperature=0.2,
            max_tokens=2400,
        )
        data = llm.parse_json_reply(raw)
        items = data if isinstance(data, list) else data.get("chapters") or []
        by_index = {int(item.get("idx", -1)): item for item in items if isinstance(item, dict)}
        refined = []
        for chapter in chapters:
            found = by_index.get(chapter["idx"])
            if not found:
                refined.append(chapter)
                continue
            title = str(found.get("title") or "").strip()[:40] or chapter["title"]
            summary = str(found.get("summary") or "").strip()[:160] or chapter["summary"]
            points = [
                str(point).strip()[:80] for point in found.get("points") or [] if str(point).strip()
            ][:4]
            refined.append({**chapter, "title": title, "summary": summary, "points": points or chapter["points"]})
        return refined
    except Exception as error:  # noqa: BLE001
        print(f"[video] 章节智能体整理失败，使用本地规则：{error}")
        return chapters


def process_video(material_id: int) -> None:
    material = db.get_material(material_id)
    if not material:
        return
    input_path = material.get("stored_path")
    if not input_path:
        raise RuntimeError("视频文件路径缺失")

    tmp_dir = tempfile.mkdtemp(prefix=f"video-{material_id}-", dir=str(config.TMP_DIR))
    try:
        info = probe(input_path)
        duration = info["duration"]
        segments: list[dict[str, Any]] = []
        text = ""
        source = "asr"

        if config.ASR_CONFIGURED and info["audio_streams"]:
            audio_path = str(Path(tmp_dir) / "audio.mp3")
            result = run(
                FFMPEG,
                [
                    "-y",
                    "-i",
                    input_path,
                    "-vn",
                    "-map",
                    "0:a:0",
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-b:a",
                    "32k",
                    audio_path,
                ],
                timeout=600,
            )
            if result.returncode != 0:
                raise RuntimeError(f"提取音轨失败：{result.stderr[-200:].strip()}")
            offset = 0.0
            for part in split_audio(audio_path, tmp_dir, duration):
                part_info = probe(part)
                transcribed = llm.transcribe_audio(part, Path(part).name)
                for segment in transcribed["segments"]:
                    segments.append(
                        {
                            "start": segment["start"] + offset,
                            "end": segment["end"] + offset,
                            "text": segment["text"],
                        }
                    )
                if transcribed["text"]:
                    text += ("\n" if text else "") + transcribed["text"]
                offset += part_info["duration"] or PART_SECONDS
            if not text.strip():
                raise RuntimeError("视频音轨中未识别到讲解内容，请确认视频包含清晰人声")
        else:
            segments = extract_subtitles(input_path)
            if not segments:
                if not config.ASR_CONFIGURED:
                    hint = "视频字幕轨无法解析，且未配置语音识别。" if info["subtitle_streams"] else "视频没有内嵌字幕，且未配置语音识别。"
                    raise RuntimeError(f"{hint}请在 .env 配置 ASR_BASE_URL / ASR_API_KEY 后重试，或上传带字幕的视频。")
                raise RuntimeError("视频中没有音轨，无法提取讲解内容")
            text = "\n".join(segment["text"] for segment in segments)
            source = "subtitle"

        normalized = normalize_segments(segments, text, duration)
        chunks = chunk_segments(normalized)
        if not chunks:
            raise RuntimeError("未能抽取到视频讲解内容")

        chapters = []
        for index, group in enumerate(group_chapters(normalized)):
            meta = local_chapter_meta(group, index)
            chapters.append(
                {
                    "idx": index,
                    "startSec": group["start"],
                    "endSec": group["end"],
                    "text": group["text"].strip(),
                    **meta,
                }
            )
        refined = refine_chapters(material, chapters)

        db.insert_chunks(material_id, chunks)
        db.insert_chapters(material_id, refined)
        db.update_material_progress(
            material_id,
            char_count=len(text),
            chunk_count=len(chunks),
            duration_sec=duration or (normalized[-1]["end"] if normalized else 0),
            status="pending",
            error=None,
        )
        agent.enqueue_enrichment(material_id)
        print(f"[video] #{material_id} {source} {round(duration)}s -> {len(chunks)} 块 / {len(refined)} 章")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
