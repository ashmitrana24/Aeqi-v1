"""Word-level diff engine for contract clauses."""

from __future__ import annotations

import difflib
from typing import TypedDict

from clauseguard.compare.normalizer import (
    normalize_for_compare,
    normalize_for_display,
)


class DiffSegment(TypedDict):
    op: str  # 'equal' | 'insert' | 'delete'
    text: str


def compute_word_diff(text_a: str, text_b: str) -> list[DiffSegment]:
    """Compute word-level diff segments between two clause texts.

    Returns a list of dicts: {'op': 'equal'|'insert'|'delete', 'text': str}.
    Pure formatting differences produce a single 'equal' segment.
    """
    if normalize_for_compare(text_a) == normalize_for_compare(text_b):
        return [{"op": "equal", "text": normalize_for_display(text_a)}]

    # Tokenize preserving word chunks
    words_a = text_a.split()
    words_b = text_b.split()

    matcher = difflib.SequenceMatcher(None, words_a, words_b)
    segments: list[DiffSegment] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            txt = " ".join(words_a[i1:i2])
            if txt:
                segments.append({"op": "equal", "text": txt})
        elif tag == "delete":
            txt = " ".join(words_a[i1:i2])
            if txt:
                segments.append({"op": "delete", "text": txt})
        elif tag == "insert":
            txt = " ".join(words_b[j1:j2])
            if txt:
                segments.append({"op": "insert", "text": txt})
        elif tag == "replace":
            del_txt = " ".join(words_a[i1:i2])
            ins_txt = " ".join(words_b[j1:j2])
            if del_txt:
                segments.append({"op": "delete", "text": del_txt})
            if ins_txt:
                segments.append({"op": "insert", "text": ins_txt})

    # Merge adjacent segments with identical op
    merged: list[DiffSegment] = []
    for seg in segments:
        if merged and merged[-1]["op"] == seg["op"]:
            merged[-1]["text"] += " " + seg["text"]
        else:
            merged.append(seg)

    return merged
