"""曾侯乙编钟声学数据（「一钟双音」声学实验室）。

史实锚点（文献可查）：
- 全套 65 件，分三层八组悬挂；钟体铭文 2828 字
- 音域 C2–D7（最低 64.8 Hz，最高 2329.1 Hz）
- 每件钟可发两音：敲击鼓部正中为「正鼓音」，敲击两侧为「侧鼓音」，
  两音多呈三度关系（小三度 41 件、大三度 23 件）
- 中层甬钟在约三个半八度内十二半音齐备，可旋宫转调

说明：下方 8 件为**示例钟**，音高按上述音域与三度关系推算，
用于交互演示；逐件实测数据以湖北省博物馆测音报告为准。
"""

from __future__ import annotations

import math
from typing import Any

# 十二律（自黄钟起）
TWELVE_LU = [
    "黄钟", "大吕", "太簇", "夹钟", "姑洗", "仲吕",
    "蕤宾", "林钟", "夷则", "南吕", "无射", "应钟",
]

# 三分损益 / 五度相生顺序（用于律盘连线）
GENERATION_ORDER = [0, 7, 2, 9, 4, 11, 6, 1, 8, 3, 10, 5]

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

MAJOR_THIRD = 2 ** (4 / 12)
MINOR_THIRD = 2 ** (3 / 12)


def _note(hz: float) -> dict[str, Any]:
    """把频率换算成音名与音分（以 A4=440 为参考，仅作对照）。"""
    midi = 69 + 12 * math.log2(hz / 440.0)
    nearest = round(midi)
    name = NOTE_NAMES[nearest % 12]
    octave = nearest // 12 - 1
    cents = round((midi - nearest) * 100)
    return {"hz": round(hz, 1), "note": f"{name}{octave}", "cents": cents}


def _bell(
    bell_id: str,
    name: str,
    layer: str,
    group: str,
    height_cm: float,
    center_hz: float,
    side_hz: float,
) -> dict[str, Any]:
    ratio = side_hz / center_hz
    if abs(ratio - MAJOR_THIRD) < 0.02:
        interval = "大三度"
    elif abs(ratio - MINOR_THIRD) < 0.02:
        interval = "小三度"
    else:
        interval = "三度"
    return {
        "id": bell_id,
        "name": name,
        "layer": layer,
        "group": group,
        "heightCm": height_cm,
        "center": _note(center_hz),
        "side": _note(side_hz),
        "interval": interval,
        "intervalCents": round(1200 * math.log2(ratio)),
    }


BELLS: list[dict[str, Any]] = [
    _bell("B-01", "下层一组 1 号", "下层", "长枚甬钟", 152.3, 64.8, 81.6),
    _bell("B-02", "下层二组 6 号（镈钟）", "下层", "镈钟", 92.5, 98.0, 123.5),
    _bell("B-03", "中层一组 1 号", "中层", "短枚甬钟", 60.0, 130.8, 164.8),
    _bell("B-04", "中层二组 1 号", "中层", "无枚甬钟", 37.2, 196.0, 246.9),
    _bell("B-05", "中层三组 1 号", "中层", "长枚甬钟", 55.0, 261.6, 329.6),
    _bell("B-06", "上层一组 7 号", "上层", "钮钟", 39.9, 392.0, 493.9),
    _bell("B-07", "上层三组 1 号", "上层", "钮钟", 20.2, 523.3, 659.3),
    _bell("B-08", "上层一组 1 号", "上层", "钮钟", 21.0, 2329.1, 2939.7),
]


def bell_data() -> dict[str, Any]:
    """返回声学实验室所需的全部数据。"""
    return {
        "instrument": {
            "name": "曾侯乙编钟",
            "dynasty": "战国早期（约公元前 433 年）",
            "unearthed": "1978 年 · 湖北随州曾侯乙墓",
            "heldBy": "湖北省博物馆",
            "totalBells": 65,
            "layers": 3,
            "groups": 8,
            "inscriptionChars": 2828,
            "range": {"low": "C2 · 64.8 Hz", "high": "D7 · 2329.1 Hz"},
            "heritageSlug": "ich-23564",
        },
        "bells": BELLS,
        "twelveLu": TWELVE_LU,
        "generationOrder": GENERATION_ORDER,
        "note": "示例钟音高按文献音域与三度关系推算，用于交互演示；实测数据以湖北省博物馆测音报告为准。",
        "sources": [
            {"name": "维基百科·曾侯乙编钟", "url": "https://zh.wikipedia.org/wiki/曾侯乙编钟"},
            {"name": "中国非物质文化遗产网·青铜编钟制作技艺", "url": "https://www.ihchina.cn/project_details/23564.html"},
        ],
    }
