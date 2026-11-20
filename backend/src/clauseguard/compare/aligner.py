"""Clause alignment algorithm for contract version comparison.

Alignment pipeline:
1. Input: stored clauses from document A and document B.
2. Pairwise similarity: token-set prefilter followed by difflib SequenceMatcher ratio
   on normalised text.
3. Priority matching:
   a) Same clause number (clause_id) AND text similarity >= 0.6 -> match.
   b) Best global match on text similarity (threshold 0.5, greedy descending score, 1-to-1).
   c) Unmatched in A -> removed; unmatched in B -> added.
   d) For matched pairs:
      - moved: if clause_id differs OR relative order differs (inversion/rank-crossing).
      - retitled: if normalised heading differs.
   Alignment survives renumbering (e.g. an inserted clause shifting numbers by 1).
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass

from clauseguard.compare.normalizer import normalize_for_compare


@dataclass(frozen=True)
class ClauseData:
    order_idx: int
    clause_id: str
    heading: str
    text: str
    level: int = 1
    kind: str = "clause"
    clause_type: str | None = None


@dataclass
class AlignedPair:
    clause_a: ClauseData | None
    clause_b: ClauseData | None
    status: str  # 'unchanged' | 'modified' | 'added' | 'removed'
    moved: bool = False
    retitled: bool = False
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
) -> tuple[list[AlignedPair], bool]:
    """Align clauses from Document A and Document B.

    Returns:
        (aligned_pairs, too_different)
    """
    norm_a = [normalize_for_compare(c.text) for c in clauses_a]
    norm_b = [normalize_for_compare(c.text) for c in clauses_b]

    matched_a: dict[int, int] = {}  # idx_a -> idx_b
    matched_b: dict[int, int] = {}  # idx_b -> idx_a
    match_sims: dict[tuple[int, int], float] = {}

    # Step a: same clause number AND text similarity >= 0.6 (one-to-one, greedy by descending similarity)
    step_a_candidates: list[tuple[float, int, int]] = []
    for ia, ca in enumerate(clauses_a):
        for ib, cb in enumerate(clauses_b):
            if ca.clause_id == cb.clause_id and ca.clause_id not in ("0", "U"):
                sim = calculate_similarity(norm_a[ia], norm_b[ib])
                if sim >= 0.6:
                    step_a_candidates.append((sim, ia, ib))

    step_a_candidates.sort(key=lambda item: (-item[0], item[1], item[2]))
    for sim, ia, ib in step_a_candidates:
        if ia not in matched_a and ib not in matched_b:
            matched_a[ia] = ib
            matched_b[ib] = ia
            match_sims[(ia, ib)] = sim

    # Step b: best global match for unaligned clauses (similarity >= 0.5, greedy descending)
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
    # Sort matched pairs by order in document A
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

    # Include all matched pairs and removed pairs from A
    used_b: set[int] = set()

    for ia, ca in enumerate(clauses_a):
        if ia in matched_a:
            ib = matched_a[ia]
            cb = clauses_b[ib]
            used_b.add(ib)
            sim = match_sims.get((ia, ib), 1.0)
            is_identical = norm_a[ia] == norm_b[ib]
            status = "unchanged" if is_identical else "modified"

            # Check moved
            moved = (ca.clause_id != cb.clause_id) or (ia in inversions)

            # Check retitled
            norm_heading_a = normalize_for_compare(ca.heading)
            norm_heading_b = normalize_for_compare(cb.heading)
            retitled = norm_heading_a != norm_heading_b

            pairs.append(
                AlignedPair(
                    clause_a=ca,
                    clause_b=cb,
                    status=status,
                    moved=moved,
                    retitled=retitled,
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
