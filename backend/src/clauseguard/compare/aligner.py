"""Clause alignment algorithm for contract version comparison.

Alignment pipeline:
1. Input: stored clauses from document A and document B.
2. Normalisation for comparison: NFKC, collapse whitespace, strip repeated page
   footers/headers and bare page numbers.
3. Priority matching:
   a) Preamble clause 0 match.
   b) Same clause number (clause_id) AND same normalised heading (or heading similarity >= 0.8)
      -> force-match regardless of text similarity.
      If text similarity < 0.5, marked as rewritten=True.
   c) Same clause number, but heading differs: if heading overlap or text similarity >= 0.2
      -> match with retitled=True (and rewritten=True if text similarity < 0.5).
   d) Same heading, different clause number: if text similarity >= 0.2 -> match with moved=True.
   e) Best global match on text similarity (threshold 0.5, greedy descending score, 1-to-1).
   f) Unmatched in A -> removed; unmatched in B -> added.
4. Survival of renumbering and structural changes.
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass

from clauseguard.compare.normalizer import (
    find_repeating_lines,
    normalize_for_compare,
)


@dataclass(frozen=True)
class ClauseData:
    order_idx: int
    clause_id: str
    heading: str
    text: str
    level: int = 1
    kind: str = "clause"
    clause_type: str | None = None
    page_start: int | None = None


@dataclass
class AlignedPair:
    clause_a: ClauseData | None
    clause_b: ClauseData | None
    status: str  # 'unchanged' | 'modified' | 'added' | 'removed'
    moved: bool = False
    retitled: bool = False
    rewritten: bool = False
    similarity: float = 0.0


def calculate_similarity(norm_a: str, norm_b: str) -> float:
    """Calculate text similarity with token-set prefilter and difflib ratio on tokens."""
    if norm_a == norm_b:
        return 1.0
    if not norm_a or not norm_b:
        return 0.0

    tokens_a = norm_a.split()
    tokens_b = norm_b.split()
    if not tokens_a and not tokens_b:
        return 1.0
    if not tokens_a or not tokens_b:
        return 0.0

    set_a = set(tokens_a)
    set_b = set(tokens_b)

    # Jaccard prefilter
    intersection = len(set_a & set_b)
    union = len(set_a | set_b)
    jaccard = intersection / union if union > 0 else 0.0

    # If token vocabulary overlap is very low, difflib ratio cannot reach 0.5
    if jaccard < 0.2 and len(tokens_a) > 5 and len(tokens_b) > 5:
        return jaccard * 0.5

    return difflib.SequenceMatcher(None, tokens_a, tokens_b).ratio()


def align_clauses(
    clauses_a: list[ClauseData],
    clauses_b: list[ClauseData],
    repeating_lines: set[str] | None = None,
) -> tuple[list[AlignedPair], bool]:
    """Align clauses from Document A and Document B.

    Returns:
        (aligned_pairs, too_different)
    """
    if repeating_lines is None:
        repeating_lines = find_repeating_lines(clauses_a + clauses_b)

    norm_a = [normalize_for_compare(c.text, repeating_lines) for c in clauses_a]
    norm_b = [normalize_for_compare(c.text, repeating_lines) for c in clauses_b]

    norm_h_a = [normalize_for_compare(c.heading) for c in clauses_a]
    norm_h_b = [normalize_for_compare(c.heading) for c in clauses_b]

    matched_a: dict[int, int] = {}  # idx_a -> idx_b
    matched_b: dict[int, int] = {}  # idx_b -> idx_a
    match_sims: dict[tuple[int, int], float] = {}
    rewritten_pairs: set[tuple[int, int]] = set()

    # Step 1: Preamble clause 0 match
    for ia, ca in enumerate(clauses_a):
        if ca.clause_id == "0":
            for ib, cb in enumerate(clauses_b):
                if cb.clause_id == "0":
                    matched_a[ia] = ib
                    matched_b[ib] = ia
                    sim = calculate_similarity(norm_a[ia], norm_b[ib])
                    match_sims[(ia, ib)] = sim
                    if sim < 0.5:
                        rewritten_pairs.add((ia, ib))
                    break

    # Step 2: Same clause number AND same normalised heading (or heading sim >= 0.8)
    # Force-match regardless of text similarity
    for ia, ca in enumerate(clauses_a):
        if ia in matched_a or ca.clause_id in ("0", "U", ""):
            continue
        for ib, cb in enumerate(clauses_b):
            if ib in matched_b or cb.clause_id in ("0", "U", ""):
                continue
            if ca.clause_id == cb.clause_id:
                h_sim = calculate_similarity(norm_h_a[ia], norm_h_b[ib])
                same_heading = (norm_h_a[ia] == norm_h_b[ib]) or (h_sim >= 0.8)
                if same_heading:
                    matched_a[ia] = ib
                    matched_b[ib] = ia
                    sim = calculate_similarity(norm_a[ia], norm_b[ib])
                    match_sims[(ia, ib)] = sim
                    if sim < 0.5:
                        rewritten_pairs.add((ia, ib))
                    break

    # Step 3: Same clause number, but heading differs (retitled)
    for ia, ca in enumerate(clauses_a):
        if ia in matched_a or ca.clause_id in ("0", "U", ""):
            continue
        for ib, cb in enumerate(clauses_b):
            if ib in matched_b or cb.clause_id in ("0", "U", ""):
                continue
            if ca.clause_id == cb.clause_id:
                h_sim = calculate_similarity(norm_h_a[ia], norm_h_b[ib])
                tokens_ha = set(norm_h_a[ia].split())
                tokens_hb = set(norm_h_b[ib].split())
                token_overlap = bool(tokens_ha & tokens_hb)
                t_sim = calculate_similarity(norm_a[ia], norm_b[ib])
                if h_sim >= 0.4 or token_overlap or t_sim >= 0.2:
                    matched_a[ia] = ib
                    matched_b[ib] = ia
                    match_sims[(ia, ib)] = t_sim
                    if t_sim < 0.5:
                        rewritten_pairs.add((ia, ib))
                    break

    # Step 4: Same heading, different numbers (moved)
    step_4_candidates: list[tuple[float, int, int]] = []
    for ia, ca in enumerate(clauses_a):
        if ia in matched_a or ca.clause_id in ("0", "U", ""):
            continue
        for ib, cb in enumerate(clauses_b):
            if ib in matched_b or cb.clause_id in ("0", "U", ""):
                continue
            h_sim = calculate_similarity(norm_h_a[ia], norm_h_b[ib])
            if (norm_h_a[ia] == norm_h_b[ib] and norm_h_a[ia]) or h_sim >= 0.8:
                t_sim = calculate_similarity(norm_a[ia], norm_b[ib])
                if t_sim >= 0.2:
                    step_4_candidates.append((t_sim, ia, ib))

    step_4_candidates.sort(key=lambda item: (-item[0], item[1], item[2]))
    for t_sim, ia, ib in step_4_candidates:
        if ia not in matched_a and ib not in matched_b:
            matched_a[ia] = ib
            matched_b[ib] = ia
            match_sims[(ia, ib)] = t_sim
            if t_sim < 0.5:
                rewritten_pairs.add((ia, ib))

    # Step 5: Best global match for remaining unaligned clauses (similarity >= 0.5, greedy descending)
    candidate_pairs: list[tuple[float, int, int]] = []
    for ia, _ca in enumerate(clauses_a):
        if ia in matched_a:
            continue
        for ib, _cb in enumerate(clauses_b):
            if ib in matched_b:
                continue
            sim = calculate_similarity(norm_a[ia], norm_b[ib])
            if sim >= 0.5:
                candidate_pairs.append((sim, ia, ib))

    # Sort descending by similarity, tie-break by order indices
    candidate_pairs.sort(key=lambda item: (-item[0], item[1], item[2]))

    for sim, ia, ib in candidate_pairs:
        if ia not in matched_a and ib not in matched_b:
            matched_a[ia] = ib
            matched_b[ib] = ia
            match_sims[(ia, ib)] = sim

    # Check for relative order inversions among matched pairs
    sorted_matched = sorted(matched_a.items(), key=lambda pair: pair[0])
    b_indices = [ib for _, ib in sorted_matched]

    inversions: set[int] = set()
    for i in range(len(b_indices)):
        for j in range(i + 1, len(b_indices)):
            if b_indices[i] > b_indices[j]:
                inversions.add(sorted_matched[i][0])
                inversions.add(sorted_matched[j][0])

    # Assemble AlignedPairs
    pairs: list[AlignedPair] = []
    used_b: set[int] = set()

    for ia, ca in enumerate(clauses_a):
        if ia in matched_a:
            ib = matched_a[ia]
            cb = clauses_b[ib]
            used_b.add(ib)
            sim = match_sims.get((ia, ib), 1.0)
            is_rewritten = (ia, ib) in rewritten_pairs
            is_identical = norm_a[ia] == norm_b[ib]
            status = "unchanged" if is_identical else "modified"

            # Check moved
            moved = (ca.clause_id != cb.clause_id) or (ia in inversions)

            # Check retitled
            retitled = norm_h_a[ia] != norm_h_b[ib]

            pairs.append(
                AlignedPair(
                    clause_a=ca,
                    clause_b=cb,
                    status=status,
                    moved=moved,
                    retitled=retitled,
                    rewritten=is_rewritten,
                    similarity=sim,
                )
            )
        else:
            # Unmatched in A -> removed
            pairs.append(
                AlignedPair(
                    clause_a=ca,
                    clause_b=None,
                    status="removed",
                    moved=False,
                    retitled=False,
                    rewritten=False,
                    similarity=0.0,
                )
            )

    # Unmatched in B -> added
    for ib, cb in enumerate(clauses_b):
        if ib not in used_b:
            pairs.append(
                AlignedPair(
                    clause_a=None,
                    clause_b=cb,
                    status="added",
                    moved=False,
                    retitled=False,
                    rewritten=False,
                    similarity=0.0,
                )
            )

    # Step 9: Check too_different threshold (fewer than 20 percent of clauses align)
    total_clauses = max(len(clauses_a), len(clauses_b))
    matched_count = len(matched_a)
    if total_clauses > 0 and (matched_count / total_clauses) < 0.20:
        too_different = True
    else:
        too_different = False

    return pairs, too_different
    total_clauses = max(len(clauses_a), len(clauses_b))
    matched_count = len(matched_a)
    if total_clauses > 0 and (matched_count / total_clauses) < 0.20:
        too_different = True
    else:
        too_different = False

    return pairs, too_different
