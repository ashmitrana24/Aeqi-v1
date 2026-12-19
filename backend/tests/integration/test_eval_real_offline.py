"""eval_real.py end to end with the fake LLM, so the paid run cannot fail on plumbing.

Uses a synthetic contract only; real_contracts data is never read here.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pymupdf
import pytest

_EVAL_DIR = Path(__file__).resolve().parents[3] / "eval"
if str(_EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(_EVAL_DIR))

import eval_real  # noqa: E402

_CONTRACT = [
    "SERVICES AGREEMENT",
    "1. Term",
    "This Agreement lasts twelve (12) months from the Effective Date.",
    "2. Fees",
    "Client shall pay Rs. 50,000 per month within thirty (30) days of invoice.",
    "3. Termination",
    "Either party may terminate on sixty (60) days written notice.",
    "4. Governing Law",
    "This Agreement is governed by the laws of India.",
]


def _write_pdf(path: Path) -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    for i, line in enumerate(_CONTRACT):
        page.insert_text((50, 60 + i * 20), line, fontsize=10)
    doc.save(path)
    doc.close()


@pytest.mark.integration
def test_eval_real_runs_end_to_end_with_fake_provider(test_cfg, tmp_path: Path) -> None:
    data = tmp_path / "real_contracts"
    (data / "development").mkdir(parents=True)
    _write_pdf(data / "development" / "S01.pdf")
    (data / "collection.csv").write_text(
        "id,bucket,split,name,url,format,length,notes\n"
        "S01,synthetic,development,Synthetic Services Agreement,https://example.com/s01.pdf,pdf,short,fixture\n",
        encoding="utf-8",
    )
    (data / "questions.csv").write_text(
        "contract_id,question_id,question,type,expected_answer,key_phrases,source_clause_or_page\n"
        "S01,S01_q1,What is the monthly fee?,fact,Rs. 50000 per month.,\"50,000\",Clause 2\n"
        "S01,S01_q2,What is the late payment interest rate?,unanswerable,Not specified.,,N/A\n",
        encoding="utf-8",
    )
    out = tmp_path / "results"

    res = eval_real.run_eval(
        split="development",
        allow_dirty=True,
        data_dir=data,
        output_dir=out,
        contract_timeout_seconds=120,
        provider_override="fake",
    )

    payload = json.loads(Path(res["json_path"]).read_text(encoding="utf-8"))
    profiles = payload["contracts"]
    assert [p["status"] for p in profiles] == ["ok"], profiles
    assert profiles[0]["clause_count"] >= 4

    qs = payload["questions"]
    assert [q["question_id"] for q in qs] == ["S01_q1", "S01_q2"]
    assert all(q["status"] != "error" for q in qs), qs

    with open(res["answers_csv_path"], encoding="utf-8") as fh:
        assert len(list(csv.DictReader(fh))) == 2
    assert Path(res["findings_csv_path"]).exists()
