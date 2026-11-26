"""Word-level diff engine for contract clauses with sentence alignment."""

from __future__ import annotations

import difflib
import re
from typing import TypedDict

from clauseguard.compare.normalizer import (
    normalize_for_compare,
    normalize_for_display,
)
from clauseguard.consistency.text_index import split_sentences


class DiffSegment(TypedDict):
    op: str  # 'equal' | 'insert' | 'delete'
    text: str


def _clean_word(w: str) -> str:
    return re.sub(r"[^\w\s]", "", w).lower()


def _sentence_ratio(s1: str, s2: str) -> float:
    w1 = [_clean_word(w) for w in s1.split() if _clean_word(w)]
    w2 = [_clean_word(w) for w in s2.split() if _clean_word(w)]
    if not w1 and not w2:
        return 1.0
    if not w1 or not w2:
        return 0.0
    return difflib.SequenceMatcher(None, w1, w2).ratio()


def _diff_words_in_sentence(s_a: str, s_b: str) -> list[DiffSegment]:
    """Diff words inside a single matched sentence, ignoring punctuation-only differences."""
    words_a = s_a.split()
    words_b = s_b.split()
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
                if not re.sub(r"[^\w\s]", "", txt):
                    pass
                else:
                    segments.append({"op": "delete", "text": txt})
        elif tag == "insert":
            txt = " ".join(words_b[j1:j2])
            if txt:
                if not re.sub(r"[^\w\s]", "", txt):
                    pass
                else:
                    segments.append({"op": "insert", "text": txt})
        elif tag == "replace":
            del_words = words_a[i1:i2]
            ins_words = words_b[j1:j2]
            del_txt = " ".join(del_words)
            ins_txt = " ".join(ins_words)

            # Check if difference is punctuation-only
            if re.sub(r"[^\w\s]", "", del_txt).lower() == re.sub(r"[^\w\s]", "", ins_txt).lower():
                segments.append({"op": "equal", "text": ins_txt})
            else:
                if len(del_words) == len(ins_words):
                    sub_del: list[str] = []
                    sub_ins: list[str] = []
                    for wa, wb in zip(del_words, ins_words, strict=False):
                        if _clean_word(wa) == _clean_word(wb):
                            if sub_del:
                                segments.append({"op": "delete", "text": " ".join(sub_del)})
                                sub_del = []
                            if sub_ins:
                                segments.append({"op": "insert", "text": " ".join(sub_ins)})
                                sub_ins = []
                            segments.append({"op": "equal", "text": wb})
                        else:
                            sub_del.append(wa)
                            sub_ins.append(wb)
                    if sub_del:
                        segments.append({"op": "delete", "text": " ".join(sub_del)})
                    if sub_ins:
                        segments.append({"op": "insert", "text": " ".join(sub_ins)})
                else:
                    if del_txt:
                        segments.append({"op": "delete", "text": del_txt})
                    if ins_txt:
                        segments.append({"op": "insert", "text": ins_txt})

    return segments


def compute_word_diff(
    text_a: str,
    text_b: str,
    rewritten: bool = False,
    repeating_lines: set[str] | None = None,
) -> list[DiffSegment]:
    """Compute word-level diff segments between two clause texts.

    For clauses with multiple sentences, aligns sentence-by-sentence first,
    then computes word-level diff only inside matched sentences.
    Unmatched sentences are shown whole as removed or added.
    Punctuation-only differences are ignored.
    """
    if rewritten:
        return [
            {"op": "delete", "text": normalize_for_display(text_a, repeating_lines)},
            {"op": "insert", "text": normalize_for_display(text_b, repeating_lines)},
        ]

    if normalize_for_compare(text_a, repeating_lines) == normalize_for_compare(text_b, repeating_lines):
        return [{"op": "equal", "text": normalize_for_display(text_a, repeating_lines)}]

    clean_a = normalize_for_display(text_a, repeating_lines)
    clean_b = normalize_for_display(text_b, repeating_lines)

    s_a = split_sentences(clean_a)
    s_b = split_sentences(clean_b)

    # If only 0 or 1 sentence on both sides, diff words directly
    if len(s_a) <= 1 and len(s_b) <= 1:
        raw_segs = _diff_words_in_sentence(clean_a, clean_b)
        merged: list[DiffSegment] = []
        for seg in raw_segs:
            if not seg["text"].strip():
                continue
            if merged and merged[-1]["op"] == seg["op"]:
                merged[-1]["text"] += " " + seg["text"]
            else:
                merged.append(dict(seg))
        return merged

    # DP alignment on sentences
    n = len(s_a)
    m = len(s_b)
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    back = [[(0, 0)] * (m + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        dp[i][0] = -0.2 * i
        back[i][0] = (i - 1, 0)
    for j in range(1, m + 1):
        dp[0][j] = -0.2 * j
        back[0][j] = (0, j - 1)

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            sim = _sentence_ratio(s_a[i - 1], s_b[j - 1])
            match_score = sim if sim >= 0.50 else -0.5
            score_diag = dp[i - 1][j - 1] + match_score
            score_up = dp[i - 1][j] - 0.2
            score_left = dp[i][j - 1] - 0.2
            best = max(score_diag, score_up, score_left)
            dp[i][j] = best
            if best == score_diag:
                back[i][j] = (i - 1, j - 1)
            elif best == score_up:
                back[i][j] = (i - 1, j)
            else:
                back[i][j] = (i, j - 1)

    alignment: list[tuple[str, int | None, int | None]] = []
    curr = (n, m)
    while curr != (0, 0):
        prev = back[curr[0]][curr[1]]
        if prev == (curr[0] - 1, curr[1] - 1):
            sim = _sentence_ratio(s_a[prev[0]], s_b[prev[1]])
            if sim >= 0.50:
                alignment.append(("match", prev[0], prev[1]))
            else:
                alignment.append(("insert", None, prev[1]))
                alignment.append(("delete", prev[0], None))
        elif prev == (curr[0] - 1, curr[1]):
            alignment.append(("delete", prev[0], None))
        else:
            alignment.append(("insert", None, prev[1]))
        curr = prev

    alignment.reverse()

    all_segs: list[DiffSegment] = []
    for tag, idx_a, idx_b in alignment:
        if tag == "match" and idx_a is not None and idx_b is not None:
            all_segs.extend(_diff_words_in_sentence(s_a[idx_a], s_b[idx_b]))
        elif tag == "delete" and idx_a is not None:
            all_segs.append({"op": "delete", "text": s_a[idx_a]})
        elif tag == "insert" and idx_b is not None:
            all_segs.append({"op": "insert", "text": s_b[idx_b]})

    # Merge adjacent segments with identical op
    merged_out: list[DiffSegment] = []
    for seg in all_segs:
        if not seg["text"].strip():
            continue
        if merged_out and merged_out[-1]["op"] == seg["op"]:
            merged_out[-1]["text"] += " " + seg["text"]
        else:
            merged_out.append(dict(seg))

    return merged_out

