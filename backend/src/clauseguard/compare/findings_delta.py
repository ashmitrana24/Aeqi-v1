"""Findings delta computation for contract comparison.

Compares findings between two documents by (finding_type, matched_clause)
using the clause alignment mapping.
Outputs:
- resolved: findings present in document A but absent in document B.
- new: findings present in document B but absent in document A.
- unchanged: findings present in both documents.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class FindingItem:
    type: str
    severity: str
    clause_ref: str | None
    explanation: str
    evidence: str | None = None
    module: str | None = None
    details: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.type,
            "severity": self.severity,
            "clause_ref": self.clause_ref,
            "explanation": self.explanation,
            "evidence": self.evidence,
            "module": self.module,
            "details": self.details or {},
        }


@dataclass
class FindingsDelta:
    resolved: list[dict[str, Any]]
    new: list[dict[str, Any]]
    unchanged: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "resolved": self.resolved,
            "new": self.new,
            "unchanged": self.unchanged,
        }


def compute_findings_delta(
    findings_a: list[dict[str, Any] | Any],
    findings_b: list[dict[str, Any] | Any],
    clause_a_to_b: dict[str, str],
) -> FindingsDelta:
    """Compare findings between document A and B by (finding_type, matched_clause)."""
    # Normalize finding inputs to standard dicts
    def _to_dict(f: Any) -> dict[str, Any]:
        if isinstance(f, dict):
            return {
                "type": f.get("type", "unknown"),
                "severity": f.get("severity", "low"),
                "clause_ref": f.get("clause_ref"),
                "explanation": f.get("explanation", ""),
                "evidence": f.get("evidence"),
                "module": f.get("module"),
                "details": f.get("details", {}),
            }
        return {
            "type": getattr(f, "type", "unknown"),
            "severity": getattr(f, "severity", "low"),
            "clause_ref": getattr(f, "clause_ref", None),
            "explanation": getattr(f, "explanation", ""),
            "evidence": getattr(f, "evidence", None),
            "module": getattr(f, "module", None),
            "details": getattr(f, "details", {}),
        }

    norm_findings_a = [_to_dict(f) for f in findings_a]
    norm_findings_b = [_to_dict(f) for f in findings_b]

    # Map findings in B by (type, clause_id)
    # A finding's clause_ref in B is compared to the aligned clause_b_id for A's finding
    used_b_indices: set[int] = set()
    b_lookup: dict[tuple[str, str | None], list[int]] = {}
    for idx_b, fb in enumerate(norm_findings_b):
        key = (fb["type"], fb["clause_ref"])
        b_lookup.setdefault(key, []).append(idx_b)

    resolved: list[dict[str, Any]] = []
    unchanged: list[dict[str, Any]] = []

    for fa in norm_findings_a:
        clause_a = fa["clause_ref"]
        # Map clause_a to clause_b if possible
        mapped_clause_b = clause_a_to_b.get(clause_a, clause_a) if clause_a else None
        target_key = (fa["type"], mapped_clause_b)

        # Look for match in B
        match_idx: int | None = None
        if target_key in b_lookup:
            for candidate_idx in b_lookup[target_key]:
                if candidate_idx not in used_b_indices:
                    match_idx = candidate_idx
                    break

        # Fallback: match by type alone if clause_ref is unaligned or document-level
        if match_idx is None and mapped_clause_b is None:
            fallback_key = (fa["type"], None)
            if fallback_key in b_lookup:
                for candidate_idx in b_lookup[fallback_key]:
                    if candidate_idx not in used_b_indices:
                        match_idx = candidate_idx
                        break

        if match_idx is not None:
            used_b_indices.add(match_idx)
            unchanged.append(fa)
        else:
            resolved.append(fa)

    new_findings: list[dict[str, Any]] = [
        fb for idx_b, fb in enumerate(norm_findings_b) if idx_b not in used_b_indices
    ]

    return FindingsDelta(
        resolved=resolved,
        new=new_findings,
        unchanged=unchanged,
    )
