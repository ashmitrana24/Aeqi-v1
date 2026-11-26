"""Segmentation before/after comparison across CUAD test split, sample PDFs, 85-question contracts,
5 long-CUAD contracts, and 3 comparison fixture PDFs.

Compares segmentation results between:
- Parent rule: v2.1.0 (without header/footer line stripping and without signature block segment)
- Current rule: v2.2.0 (with compare normalizer header/footer stripping and signature block segment)

Writes results to eval/results/segmentation_before_after.csv.
"""

from __future__ import annotations

import argparse
import csv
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
OUTPUT_CSV = REPO_ROOT / "eval" / "results" / "segmentation_before_after_v2.2.1.csv"


def segment_with_parent_rule(pages: list[PageModel]) -> list[Any]:
    """Parent v2.1.0 parser rule (legacy_mode=True)."""
    return clause_mod.segment_clauses(pages, legacy_mode=True)


def segment_with_current_rule(pages: list[PageModel]) -> list[Any]:
    """Current v2.2.0 parser rule (legacy_mode=False)."""
    return clause_mod.segment_clauses(pages, legacy_mode=False)


def main() -> None:
    parser = argparse.ArgumentParser(description="Segmentation comparison report")
    parser.add_argument("--output", "-o", type=Path, default=OUTPUT_CSV, help="Output CSV path")
    args = parser.parse_args()

    out_csv = args.output
    out_csv.parent.mkdir(parents=True, exist_ok=True)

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

    # 4. 5 Long-CUAD contracts
    long_cuad_titles = [
        "LIMEENERGYCO_09_09_1999-EX-10-DISTRIBUTOR AGREEMENT",
        "WHITESMOKE,INC_11_08_2011-EX-10.26-PROMOTION AND DISTRIBUTION AGREEMENT",
        "CerenceInc_20191002_8-K_EX-10.4_11827494_EX-10.4_Intellectual Property Agreement",
        "INTRICONCORP_03_10_2009-EX-10.22-Strategic Alliance Agreement",
        "ZEBRATECHNOLOGIESCORP_04_16_2014-EX-10.1-INTELLECTUAL PROPERTY AGREEMENT",
    ]
    for title in long_cuad_titles:
        c_entry = cuad_by_title.get(title)
        if c_entry:
            ctx = c_entry.get("paragraphs", [{}])[0].get("context", "")
            pages = _chunk_raw_into_pages(ctx)
            items.append({
                "name": title,
                "type": "long_cuad",
                "pages": pages,
            })

    # 5. Three fixture PDFs
    fixture_pdfs = [
        ("software_services_agreement_india_clean.pdf", REPO_ROOT / "backend" / "tests" / "fixtures" / "compare" / "software_services_agreement_india_clean.pdf"),
        ("software_services_agreement_india_clean_v2.pdf", REPO_ROOT / "backend" / "tests" / "fixtures" / "compare" / "software_services_agreement_india_clean_v2.pdf"),
        ("software_services_agreement_india_errors.pdf", REPO_ROOT / "backend" / "tests" / "fixtures" / "compare" / "software_services_agreement_india_errors.pdf"),
    ]
    for name, path in fixture_pdfs:
        doc = pymupdf.open(str(path))
        pages = extract_pages(doc)
        items.append({
            "name": name,
            "type": "fixture_pdf",
            "pages": pages,
        })

    # Process all contracts
    rows = []
    total_before = 0
    total_after = 0
    contracts_changed = 0
    changed_contracts: list[tuple[str, int, int]] = []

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
        new_ids = sorted(after_ids - before_ids)

        sample_text = ""
        if n_after != n_before or new_ids:
            contracts_changed += 1
            changed_contracts.append((name, n_before, n_after))
            new_clause_objs = [c for c in after_clauses if str(c.clause_id) in new_ids]
            if not new_clause_objs and n_after > n_before:
                new_clause_objs = after_clauses[n_before:]
            if new_clause_objs:
                chosen = new_clause_objs[0]
                sample_body = chosen.text.strip() or (chosen.heading or "").strip()
                sample_text = sample_body.replace("\n", " ")

        rows.append({
            "contract": name,
            "type": item["type"],
            "clauses_before": n_before,
            "clauses_after": n_after,
            "new_clause_ids": ";".join(str(i) for i in new_ids),
            "sample_new_clause_text": sample_text,
        })

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["contract", "type", "clauses_before", "clauses_after", "new_clause_ids", "sample_new_clause_text"],
        )
        writer.writeheader()
        writer.writerows(rows)

    print("=" * 70)
    print("SEGMENTATION REPORT")
    print("=" * 70)
    print(f"CSV Path: {out_csv}")
    print(f"Total contracts evaluated: {len(items)}")
    print(f"Sum before: {total_before}")
    print(f"Sum after:  {total_after}")
    print(f"Contracts changed: {contracts_changed}")

    print("\n--- 5 LONG-CUAD CONTRACTS ---")
    for r in rows:
        if r["type"] == "long_cuad":
            diff = r["clauses_after"] - r["clauses_before"]
            diff_str = f"+{diff}" if diff > 0 else (str(diff) if diff < 0 else "0")
            print(f"  {r['contract'][:55]:<55} Before: {r['clauses_before']:>3} -> After: {r['clauses_after']:>3}  ({diff_str})")

    print("\n--- 3 COMPARISON FIXTURE PDFS ---")
    for r in rows:
        if r["type"] == "fixture_pdf":
            diff = r["clauses_after"] - r["clauses_before"]
            diff_str = f"+{diff}" if diff > 0 else (str(diff) if diff < 0 else "0")
            print(f"  {r['contract']:<50} Before: {r['clauses_before']:>3} -> After: {r['clauses_after']:>3}  ({diff_str})")

    print("\n--- ALL CONTRACTS WHERE CLAUSE COUNT CHANGED ---")
    for name, nb, na in changed_contracts:
        print(f"  {name[:60]:<60} {nb:>3} -> {na:>3}")


if __name__ == "__main__":
    main()
