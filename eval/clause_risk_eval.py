"""Measure the precision of each clause risk rule on CUAD contracts.

The rules were written against the CUAD train split only. This script measures them on
the val and test splits together, once. The bar a rule must clear before it may add to
the score (MIN_PRECISION_TO_SCORE, MIN_HITS_TO_SCORE) was fixed before that run.

Unit: one contract per rule. A hit is correct when:
- no_liability_cap: CUAD experts marked no "Cap On Liability" text in the contract.
- liability_outside_cap: a flagged clause carries the CUAD "Uncapped Liability" label.
- auto_renewal: CUAD experts marked "Renewal Term" text in the contract.
- the other rules: a reviewer read the flagged wording in context. CUAD has no label for
  "one-sided" or "unilateral". Verdicts are stored in
  eval/results/clause_risk_review.json. The reviewer was an AI model, not a lawyer.

History: the first run also measured a rule "auto_renewal_no_exit" (no opt-out wording
found). It was wrong on all 5 hits, so it was removed. "auto_renewal" replaced it after
those 5 hits had been read, so its result is not fully blind. No other rule was changed.

    python eval/clause_risk_eval.py --sheet sheet.txt    # write the wording to review
    python eval/clause_risk_eval.py --write              # score and save the results
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from clauseguard.clauses.training.cuad_data import (
    LabeledClause,
    extract_contract_clauses,
    load_cuad_raw,
)
from clauseguard.clauses.training.evaluate import wilson_score_interval
from clauseguard.clauses.training.split import partition_contracts
from clauseguard.risk.clause_risk import (
    CLAUSE_RISK_VERSION,
    MIN_HITS_TO_SCORE,
    MIN_PRECISION_TO_SCORE,
    RELIABILITY_PATH,
    RULES,
    ClauseText,
    _sentences,
)

ROOT = Path(__file__).resolve().parents[1]
REVIEW_PATH = ROOT / "eval/results/clause_risk_review.json"
RESULT_PATH = ROOT / "eval/results/clause_risk.json"
EXPERT_LABELLED = ("no_liability_cap", "liability_outside_cap", "auto_renewal")
CONTEXT = {
    "one_sided_indemnity": r"indemnif|hold\w* harmless",
    "one_sided_termination": r"(?:terminat|cancel)[^.;]*(?:convenience|cause|reason|any time|notice)|(?:convenience|any time)[^.;]*(?:terminat|cancel)",
    "broad_non_compete": r"compet",
    "unilateral_amendment": r"\b(?:amend|modif|revis|chang)\w*",
}


def as_rule_input(clauses: list[LabeledClause]) -> list[ClauseText]:
    # Only the text goes to the rules. The expert labels are used for scoring alone.
    return [ClauseText(clause_id=str(i), text=c.text, heading=c.heading) for i, c in enumerate(clauses)]


def key(rule: str, title: str) -> str:
    return f"{rule}:{hashlib.sha256(title.encode()).hexdigest()[:12]}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sheet", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()

    raw = load_cuad_raw()
    split = partition_contracts([c["title"] for c in raw], seed=42)
    contracts = {
        c["title"]: extract_contract_clauses(c)[0] for c in raw if split.get_split(c["title"]) in ("val", "test")
    }
    review = json.loads(REVIEW_PATH.read_text(encoding="utf-8"))["verdicts"] if REVIEW_PATH.exists() else {}

    results: dict[str, dict] = {}
    sheet: list[str] = []
    for rule in RULES:
        hits = correct = unreviewed = 0
        for title, clauses in contracts.items():
            found = rule.find(as_rule_input(clauses)) if clauses else []
            if not found:
                continue
            hits += 1
            if rule.name == "no_liability_cap":
                correct += not any("cap_on_liability" in c.labels for c in clauses)
            elif rule.name == "liability_outside_cap":
                correct += any("uncapped_liability" in clauses[int(h.clause.clause_id)].labels for h in found)
            elif rule.name == "auto_renewal":
                correct += any("renewal_term" in c.labels for c in clauses)
            else:
                verdict = review.get(key(rule.name, title))
                unreviewed += verdict is None
                correct += bool(verdict and verdict["correct"])
                shown = {h.evidence[:80] for h in found}
                sheet.append(f"\n=== {key(rule.name, title)} party={found[0].party} :: {title[:60]}")
                sheet += [f"  HIT {h.evidence}" for h in found[:3]]
                others = [
                    s[max(0, m.start() - 130):m.end() + 130]
                    for c in clauses for s in _sentences(c.text)
                    if s[:80] not in shown and (m := re.search(CONTEXT[rule.name], s, re.IGNORECASE))
                ]
                sheet += [f"   -  {o}" for o in others[:10]]
        if unreviewed:
            print(f"{rule.name}: {hits} hits, {unreviewed} not reviewed yet")
            continue
        if not hits:
            print(f"{rule.name}: 0 hits, unmeasured")
            continue
        low, high = wilson_score_interval(correct, hits)
        results[rule.name] = {
            "precision": round(correct / hits, 3), "correct": correct, "hits": hits,
            "ci95": [round(low, 3), round(high, 3)],
            "judged_by": "cuad_expert_labels" if rule.name in EXPERT_LABELLED else "ai_review",
            "adds_to_score": correct / hits >= MIN_PRECISION_TO_SCORE and hits >= MIN_HITS_TO_SCORE,
        }
        print(rule.name, results[rule.name])

    if args.sheet:
        args.sheet.write_text("\n".join(sheet), encoding="utf-8")
    if args.write:
        payload = {
            "version": CLAUSE_RISK_VERSION, "dataset": "CUAD v1, val and test splits (seed 42)",
            "contracts": len(contracts), "min_precision_to_score": MIN_PRECISION_TO_SCORE,
            "min_hits_to_score": MIN_HITS_TO_SCORE, "rules": results,
        }
        text = json.dumps(payload, indent=2) + "\n"
        RESULT_PATH.write_text(text, encoding="utf-8")
        RELIABILITY_PATH.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
