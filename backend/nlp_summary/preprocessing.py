"""Read-only normalization with Python character offsets into original text."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import re
import unicodedata
from typing import Any

_BOUNDARY = re.compile(r"(?<=[.!?…])(?:[ \t]+|\r?\n+)|\r?\n+")
_TOKEN = re.compile(r"\w+", re.UNICODE)


@dataclass(frozen=True)
class Unit:
    unit_id: str
    segment_id: int | str
    sequence_order: int
    speaker: str
    text: str
    char_start: int
    char_end: int
    start: float | None
    end: float | None

    def to_dict(self) -> dict:
        return asdict(self)


def tokens(text: str) -> list[str]:
    """Vietnamese syllables/numbers, not Vietnamese word segmentation."""
    return _TOKEN.findall(unicodedata.normalize("NFC", text).casefold())


def split_segments(segments: list[dict[str, Any]]) -> list[Unit]:
    if not isinstance(segments, list):
        raise ValueError("segments must be a list")
    seen_ids, seen_orders = set(), set()
    for s in segments:
        if not isinstance(s, dict):
            raise ValueError("each segment must be an object")
        sid, order = s.get("id"), s.get("sequence_order")
        if isinstance(sid, bool) or not isinstance(sid, (str, int)) or str(sid).strip() == "":
            raise ValueError("each segment needs an integer/string id")
        if sid in seen_ids or str(sid) in {str(x) for x in seen_ids}:
            raise ValueError("duplicate segment id")
        if type(order) is not int or order < 0 or order in seen_orders:
            raise ValueError("sequence_order must be unique nonnegative integers")
        if not isinstance(s.get("text"), str) or not isinstance(s.get("speaker"), str):
            raise ValueError("segment text and speaker must be strings")
        start, end = s.get("start"), s.get("end")
        if (start is None) != (end is None):
            raise ValueError("start/end must both be null or both be seconds")
        if start is not None:
            import math
            if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in (start, end)) or not 0 <= start <= end:
                raise ValueError("invalid segment timestamps")
        seen_ids.add(sid)
        seen_orders.add(order)
    units = []
    for s in sorted(segments, key=lambda x: x["sequence_order"]):
        text = s["text"]
        boundaries = [0] + [m.end() for m in _BOUNDARY.finditer(text)] + [len(text)]
        for left, right in zip(boundaries, boundaries[1:]):
            raw = text[left:right]
            if not raw.strip():
                continue
            begin = left + len(raw) - len(raw.lstrip())
            end = left + len(raw.rstrip())
            units.append(Unit(
                unit_id=f"seg:{s['id']}:{begin}-{end}", segment_id=s["id"],
                sequence_order=s["sequence_order"], speaker=s["speaker"],
                text=text[begin:end], char_start=begin, char_end=end,
                start=s.get("start"), end=s.get("end"),
            ))
    return units
