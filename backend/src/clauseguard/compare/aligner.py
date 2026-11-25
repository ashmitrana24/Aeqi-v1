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


def calculate_similarity(norm_a: str, norm_b: str, norm_h_a: str = "", norm_h_b: str = "") -> float:
    """Calculate text similarity with token-set prefilter and difflib ratio on tokens."""
    # Empty-body clauses: never align two clauses by text similarity when both bodies
    # are empty or shorter than 20 characters. Match those by number/heading/order only.
    if len(norm_a.strip()) < 20 and len(norm_b.strip()) < 20:
        if norm_h_a and norm_h_b:
            tokens_ha = norm_h_a.split()
            tokens_hb = norm_h_b.split()
            if tokens_ha and tokens_hb:
                h_sim = difflib.SequenceMatcher(None, tokens_ha, tokens_hb).ratio()
                return h_sim if h_sim >= 0.8 else 0.0
        return 0.0

    if norm_a == norm_b and norm_a:
        return 1.0
    if not norm_a and not norm_b:
        if norm_h_a and norm_h_b:
            tokens_ha = norm_h_a.split()
            tokens_hb = norm_h_b.split()
            return difflib.SequenceMatcher(None, tokens_ha, tokens_hb).ratio()
        return 0.0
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

    # Step 1b: Signatures segment match
    for ia, ca in enumerate(clauses_a):
        if ia in matched_a:
            continue
        if ca.clause_id == "SIG" or getattr(ca, "kind", "") == "signatures":
            for ib, cb in enumerate(clauses_b):
                if ib in matched_b:
                    continue
                if cb.clause_id == "SIG" or getattr(cb, "kind", "") == "signatures":
                    matched_a[ia] = ib
                    matched_b[ib] = ia
                    sim = calculate_similarity(norm_a[ia], norm_b[ib], norm_h_a[ia], norm_h_b[ib])
                    match_sims[(ia, ib)] = sim
                    if sim < 0.5:
                        rewritten_pairs.add((ia, ib))
                    break

    # Step 2: Same clause number AND same normalised heading (or heading sim >= 0.8)
    # Force-match regardless of text similarity
    for ia, ca in enumerate(clauses_a):
        if ia in matched_a or ca.clause_id in ("0", "SIG", "U", ""):
            continue
        for ib, cb in enumerate(clauses_b):
            if ib in matched_b or cb.clause_id in ("0", "SIG", "U", ""):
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
        if ia in matched_a or ca.clause_id in ("0", "SIG", "U", ""):
            continue
        for ib, cb in enumerate(clauses_b):
            if ib in matched_b or cb.clause_id in ("0", "SIG", "U", ""):
                continue
            if ca.clause_id == cb.clause_id:
                h_sim = calculate_similarity(norm_h_a[ia], norm_h_b[ib])
                tokens_ha = set(norm_h_a[ia].split())
                tokens_hb = set(norm_h_b[ib].split())
                token_overlap = bool(tokens_ha & tokens_hb)
                if len(norm_a[ia].strip()) < 20 and len(norm_b[ib].strip()) < 20:
                    can_match = h_sim >= 0.4 or token_overlap
                    t_sim = 1.0 if norm_a[ia] == norm_b[ib] else 0.0
                else:
                    t_sim = calculate_similarity(norm_a[ia], norm_b[ib])
                    can_match = h_sim >= 0.4 or token_overlap or t_sim >= 0.2
                if can_match:
                    matched_a[ia] = ib
                    matched_b[ib] = ia
                    match_sims[(ia, ib)] = t_sim
                    if t_sim < 0.5:
                        rewritten_pairs.add((ia, ib))
                    break

    # Step 4: Order-preserving LCS / Needleman-Wunsch over remaining unaligned clauses
    unmatched_a = [ia for ia in range(len(clauses_a)) if ia not in matched_a]
    unmatched_b = [ib for ib in range(len(clauses_b)) if ib not in matched_b]

    if unmatched_a and unmatched_b:
        uN = len(unmatched_a)
        uM = len(unmatched_b)
        dp = [[0.0] * (uM + 1) for _ in range(uN + 1)]
        parent = [[(0, 0)] * (uM + 1) for _ in range(uN + 1)]
        sim_sub = [[0.0] * uM for _ in range(uN)]

        for ui in range(uN):
            ia = unmatched_a[ui]
            for uj in range(uM):
                ib = unmatched_b[uj]
                sim = calculate_similarity(norm_a[ia], norm_b[ib], norm_h_a[ia], norm_h_b[ib])
                sim_sub[ui][uj] = sim

        for i in range(1, uN + 1):
            for j in range(1, uM + 1):
                ui = i - 1
                uj = j - 1
                sim = sim_sub[ui][uj]

                best_val = dp[i - 1][j]
                best_p = (i - 1, j)

                if dp[i][j - 1] > best_val:
                    best_val = dp[i][j - 1]
                    best_p = (i, j - 1)

                if sim >= 0.45:
                    cand = dp[i - 1][j - 1] + sim
                    if cand > best_val:
                        best_val = cand
                        best_p = (i - 1, j - 1)

                dp[i][j] = best_val
                parent[i][j] = best_p

        curr_i, curr_j = uN, uM
        while curr_i > 0 or curr_j > 0:
            pi, pj = parent[curr_i][curr_j]
            if pi == curr_i - 1 and pj == curr_j - 1:
                ui = curr_i - 1
                uj = curr_j - 1
                sim = sim_sub[ui][uj]
                if sim >= 0.45:
                    ia = unmatched_a[ui]
                    ib = unmatched_b[uj]
                    matched_a[ia] = ib
                    matched_b[ib] = ia
                    match_sims[(ia, ib)] = sim
            curr_i, curr_j = pi, pj

    # Step 5: Moved clauses ONLY above high similarity threshold (>= 0.85)
    rem_a = [ia for ia in range(len(clauses_a)) if ia not in matched_a]
    rem_b = [ib for ib in range(len(clauses_b)) if ib not in matched_b]
    moved_candidates: list[tuple[float, int, int]] = []
    for ia in rem_a:
        for ib in rem_b:
            sim = calculate_similarity(norm_a[ia], norm_b[ib], norm_h_a[ia], norm_h_b[ib])
            if sim >= 0.85:
                moved_candidates.append((sim, ia, ib))
    moved_candidates.sort(key=lambda item: (-item[0], item[1], item[2]))
    for sim, ia, ib in moved_candidates:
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
