"""Core comparison engine orchestrator.

Pure functions only: no I/O, deterministic output.
Given the same inputs, produces byte-identical JSON-serialisable output.
"""

from __future__ import annotations

from typing import Any

from clauseguard.compare.aligner import ClauseData, align_clauses
from clauseguard.compare.diff import compute_word_diff
from clauseguard.compare.findings_delta import compute_findings_delta
from clauseguard.compare.materiality import MaterialChange, extract_clause_changes

ALGORITHM_VERSION = "1.0.0"


def compare_documents(
    clauses_a: list[dict[str, Any] | Any],
    clauses_b: list[dict[str, Any] | Any],
    findings_a: list[dict[str, Any] | Any] | None = None,
    findings_b: list[dict[str, Any] | Any] | None = None,
    clause_types_a: dict[str, str] | None = None,
    clause_types_b: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Execute complete deterministic comparison between Document A and Document B.

    Returns single dictionary compliant with the comparison schema and algorithm_version.
    """
    # 1. Convert clause inputs to ClauseData
    def _to_clause_data(c: Any, type_map: dict[str, str] | None) -> ClauseData:
        if isinstance(c, dict):
            cid = str(c.get("clause_id", ""))
            return ClauseData(
                order_idx=int(c.get("order_idx", 0)),
                clause_id=cid,
                heading=str(c.get("heading", "")),
                text=str(c.get("text", "")),
                level=int(c.get("level", 1)),
                kind=str(c.get("kind", "clause")),
                clause_type=type_map.get(cid) if type_map else c.get("clause_type"),
            )
        cid = str(getattr(c, "clause_id", ""))
        return ClauseData(
            order_idx=int(getattr(c, "order_idx", 0)),
            clause_id=cid,
            heading=str(getattr(c, "heading", "")),
            text=str(getattr(c, "text", "")),
            level=int(getattr(c, "level", 1)),
            kind=str(getattr(c, "kind", "clause")),
            clause_type=type_map.get(cid) if type_map else getattr(c, "clause_type", None),
        )

    list_a = [_to_clause_data(c, clause_types_a) for c in (clauses_a or [])]
    list_b = [_to_clause_data(c, clause_types_b) for c in (clauses_b or [])]

    # 2. Align clauses
    aligned_pairs, too_different = align_clauses(list_a, list_b)

    # 3. Process pairs: word-level diff, materiality extraction
    aligned_clauses_out: list[dict[str, Any]] = []
    material_changes: list[MaterialChange] = []
    change_counter = 1

    clause_map_a_to_b: dict[str, str] = {}

    counts = {
        "unchanged": 0,
        "modified": 0,
        "added": 0,
        "removed": 0,
        "moved": 0,
        "retitled": 0,
        "material_changes": 0,
    }

    for pair in aligned_pairs:
        ca = pair.clause_a
        cb = pair.clause_b
        cid_a = ca.clause_id if ca else None
        cid_b = cb.clause_id if cb else None

        if cid_a and cid_b:
            clause_map_a_to_b[cid_a] = cid_b

        pair_material_ids: list[str] = []

        if pair.status == "unchanged" and ca and cb:
            counts["unchanged"] += 1
            if pair.moved:
                counts["moved"] += 1
            if pair.retitled:
                counts["retitled"] += 1
            diff_segs = compute_word_diff(ca.text, cb.text)

        elif pair.status == "modified" and ca and cb:
            counts["modified"] += 1
            if pair.moved:
                counts["moved"] += 1
            if pair.retitled:
                counts["retitled"] += 1
            diff_segs = compute_word_diff(ca.text, cb.text)

            # Extract material changes
            c_list, change_counter = extract_clause_changes(
                cid_a, cid_b, ca.text, cb.text, start_id_counter=change_counter
            )
            for ch in c_list:
                material_changes.append(ch)
                pair_material_ids.append(ch.id)

        elif pair.status == "removed" and ca:
            counts["removed"] += 1
            diff_segs = [{"op": "delete", "text": ca.text}]
            # Whole clause removed is a material change
            ch = MaterialChange(
                id=f"c{change_counter}",
                kind="clause_removed",
                clause_a=cid_a,
                clause_b=None,
                old=f"{ca.heading}: {ca.text}".strip(),
                new="",
            )
            change_counter += 1
            material_changes.append(ch)
            pair_material_ids.append(ch.id)

        elif pair.status == "added" and cb:
            counts["added"] += 1
            diff_segs = [{"op": "insert", "text": cb.text}]
            # Whole clause added is a material change
            ch = MaterialChange(
                id=f"c{change_counter}",
                kind="clause_added",
                clause_a=None,
                clause_b=cid_b,
                old="",
                new=f"{cb.heading}: {cb.text}".strip(),
            )
            change_counter += 1
            material_changes.append(ch)
            pair_material_ids.append(ch.id)
        else:
            diff_segs = []

        aligned_clauses_out.append(
            {
                "clause_a_id": cid_a,
                "clause_b_id": cid_b,
                "status": pair.status,
                "moved": pair.moved,
                "retitled": pair.retitled,
                "similarity": round(pair.similarity, 4),
                "heading_a": ca.heading if ca else None,
                "heading_b": cb.heading if cb else None,
                "type_a": ca.clause_type if ca else None,
                "type_b": cb.clause_type if cb else None,
                "diff_segments": diff_segs,
                "material_change_ids": pair_material_ids,
            }
        )

    counts["material_changes"] = len(material_changes)

    # 4. Findings delta
    findings_delta = compute_findings_delta(
        findings_a or [], findings_b or [], clause_map_a_to_b
    )

    return {
        "algorithm_version": ALGORITHM_VERSION,
        "too_different": too_different,
        "counts": counts,
        "aligned_clauses": aligned_clauses_out,
        "material_changes": [ch.to_dict() for ch in material_changes],
        "findings_delta": findings_delta.to_dict(),
    }
