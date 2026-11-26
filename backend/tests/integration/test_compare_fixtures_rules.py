"""Integration test verifying consistency rules against the three compare fixtures.

Requirements:
- software_services_agreement_india_errors.pdf must flag both:
  1) percentage_amount_mismatch (GST arithmetic)
  2) date_order_conflict (milestone sequence)
- software_services_agreement_india_clean.pdf must give zero findings for these rules.
- software_services_agreement_india_clean_v2.pdf must give zero findings for these rules.
"""

from pathlib import Path

from clauseguard.consistency.run import analyze
from clauseguard.parsing.parse_document import parse_document

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "compare"


def test_errors_fixture_flags_gst_and_milestones():
    doc = parse_document((FIXTURES_DIR / "software_services_agreement_india_errors.pdf").read_bytes())
    report = analyze(doc)

    # 1. Percentage amount mismatch (GST)
    pct_findings = [f for f in report.findings if f.type == "percentage_amount_mismatch"]
    assert len(pct_findings) >= 1
    f_pct = pct_findings[0]
    assert "18%" in f_pct.explanation
    assert "Rs. 18,50,000" in f_pct.explanation
    assert "Rs. 3,63,000" in f_pct.explanation

    # 2. Milestone date sequence
    ms_findings = [
        f for f in report.findings
        if f.type == "date_order_conflict" and f.details.get("rule_id") == "CONSISTENCY_MILESTONE_DATE_ORDER_CONFLICT"
    ]
    assert len(ms_findings) >= 1
    f_ms = ms_findings[0]
    assert "Milestone 2" in f_ms.explanation
    assert "Milestone 1" in f_ms.explanation
    assert "10th June, 2025" in f_ms.explanation
    assert "30th July, 2025" in f_ms.explanation


def test_clean_fixtures_produce_no_false_alarms():
    for name in ["software_services_agreement_india_clean.pdf", "software_services_agreement_india_clean_v2.pdf"]:
        doc = parse_document((FIXTURES_DIR / name).read_bytes())
        report = analyze(doc)

        pct_findings = [f for f in report.findings if f.type == "percentage_amount_mismatch"]
        ms_findings = [
            f for f in report.findings
            if f.type == "date_order_conflict" and f.details.get("rule_id") == "CONSISTENCY_MILESTONE_DATE_ORDER_CONFLICT"
        ]
        assert len(pct_findings) == 0, f"Unexpected percentage finding in {name}"
        assert len(ms_findings) == 0, f"Unexpected milestone finding in {name}"
