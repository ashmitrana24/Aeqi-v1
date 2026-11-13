"""Segmentation before/after comparison across CUAD test split, sample PDFs, and 85-question contracts.

Compares segmentation results between:
- Parent rule: without the dotted subsection regex added in commit 6e1af49
- Current rule: with the dotted subsection regex added in commit 6e1af49

Writes results to eval/results/segmentation_before_after.csv.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Any

import pymupdf

from clauseguard.ask.eval_answers import (
    CUAD_CONTRACTS_DEF,
    INJECTION_CONTRACTS_DEF,
    SYNTHETIC_CONTRACTS_DEF,
)
from clauseguard.clauses.training.cuad_data import _chunk_raw_into_pages, load_cuad_raw
from clauseguard.clauses.training.split import partition_contracts
from clauseguard.parsing import clauses as clause_mod
from clauseguard.parsing.extract import extract_pages
from clauseguard.schemas.parsed import PageModel

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
OUTPUT_CSV = REPO_ROOT / "eval" / "results" / "segmentation_before_after.csv"


def _split_embedded_headings_parent(text: str) -> list[str]:
    """Parent commit rule before commit 6e1af49 (omits the dotted subsection regex)."""
    t = text.replace("\r\n", "\n").replace("\r", "\n")
    # Break before ARTICLE / Section
    t = re.sub(
        r"(\bARTICLE\s+[IVXLCDM\d]+[^\n.;]{0,60}?)\s+(?=(?:Section\s+\d+|\d+\.\d+\s+[A-Z]))",
        r"\1\n",
        t,
        flags=re.IGNORECASE,
    )
    # Break before inline Section N.N
    t = re.sub(
        r'([.;!?)"\u201d\u2019])\s+(?=Section\s+\d+(?:\.\d+)*\b)',
        r"\1\n",
        t,
        flags=re.IGNORECASE,
    )
    # Break after period/paren/quote before standalone numbered section heading
    t = re.sub(
        r'([.;!?)"\u201d\u2019])\s+(?=\d{1,3}\.\s+[A-Z])',
        r"\1\n",
        t,
    )
    return [ln for ln in t.split("\n") if ln.strip()]


def segment_with_parent_rule(pages: list[PageModel]) -> list[Any]:
    orig = clause_mod._split_embedded_headings
    clause_mod._split_embedded_headings = _split_embedded_headings_parent
    try:
        return clause_mod.segment_clauses(pages)
    finally:
        clause_mod._split_embedded_headings = orig


def segment_with_current_rule(pages: list[PageModel]) -> list[Any]:
    return clause_mod.segment_clauses(pages)


def main() -> None:
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    items: list[dict[str, Any]] = []

    # 1. 102 CUAD test-split contracts
    raw_cuad = load_cuad_raw()
    all_titles = [c["title"] for c in raw_cuad if c.get("title")]
    split = partition_contracts(all_titles, seed=42)
    test_titles = set(split.test_contracts)
    cuad_by_title = {c["title"]: c for c in raw_cuad if c.get("title")}

    for title in sorted(test_titles):
        c_entry = cuad_by_title[title]
        ctx = c_entry.get("paragraphs", [{}])[0].get("context", "")
        pages = _chunk_raw_into_pages(ctx)
        items.append({
            "name": title,
            "type": "cuad_test_split",
            "pages": pages,
        })

    # 2. Two sample PDFs
    sample_pdfs = [
        ("clean_consulting_agreement.pdf", REPO_ROOT / "frontend" / "public" / "samples" / "clean_consulting_agreement.pdf"),
        ("amount_and_date_discrepancy.pdf", REPO_ROOT / "frontend" / "public" / "samples" / "amount_and_date_discrepancy.pdf"),
    ]
    for name, path in sample_pdfs:
        doc = pymupdf.open(str(path))
        pages = extract_pages(doc)
        items.append({
            "name": name,
            "type": "sample_pdf",
            "pages": pages,
        })

    # 3. 85-question contracts (Synthetic, CUAD gold, Injection)
    all_85_defs = SYNTHETIC_CONTRACTS_DEF + CUAD_CONTRACTS_DEF + INJECTION_CONTRACTS_DEF
    for s_def in all_85_defs:
        full_text = "\n\n".join(f"{h}: {t}" for _, h, t in s_def["clauses"])
        p = PageModel(
            page_no=1,
            text=full_text,
            width=612.0,
            height=792.0,
            char_count=len(full_text),
            spans=[],
        )
        items.append({
            "name": s_def["title"],
            "type": "eval_85_contract",
            "pages": [p],
        })

    # Process all contracts
    rows = []
    total_before = 0
    total_after = 0
    contracts_changed = 0
    changed_contracts_samples: list[dict[str, Any]] = []

    for item in items:
        name = item["name"]
        pages = item["pages"]

        before_clauses = segment_with_parent_rule(pages)
        after_clauses = segment_with_current_rule(pages)

        n_before = len(before_clauses)
        n_after = len(after_clauses)

        total_before += n_before
        total_after += n_after

        before_ids = {c.clause_id for c in before_clauses}
        after_ids = {c.clause_id for c in after_clauses}
        new_ids = sorted(list(after_ids - before_ids))

        sample_text = ""
        if n_after != n_before or new_ids:
            contracts_changed += 1
            # Find newly split clauses
            new_clause_objs = [c for c in after_clauses if str(c.clause_id) in new_ids]
            if not new_clause_objs and n_after > n_before:
                new_clause_objs = after_clauses[n_before:]
            if new_clause_objs and len(changed_contracts_samples) < 3:
                chosen = new_clause_objs[0]
                sample_body = chosen.text.strip() or (chosen.heading or "").strip()
                sample_text = sample_body.replace("\n", " ")
                changed_contracts_samples.append({
                    "contract": name,
                    "clause_id": chosen.clause_id,
                    "text": sample_text,
                })

        rows.append({
            "contract": name,
            "clauses_before": n_before,
            "clauses_after": n_after,
            "new_clause_ids": ";".join(str(i) for i in new_ids),
            "sample_new_clause_text": sample_text,
        })

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["contract", "clauses_before", "clauses_after", "new_clause_ids", "sample_new_clause_text"],
        )
        writer.writeheader()
        writer.writerows(rows)

    # Print only the CSV path and the totals
    print(f"CSV Path: {OUTPUT_CSV.resolve()}")
    print(f"Sum before: {total_before}")
    print(f"Sum after: {total_after}")
    print(f"Contracts changed: {contracts_changed}")


if __name__ == "__main__":
    main()
