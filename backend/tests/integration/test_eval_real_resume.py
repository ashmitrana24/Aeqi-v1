"""The real-contract eval survives an interruption and can be run again (Phase 6C)."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_REPO_ROOT / "eval"))

import eval_real  # noqa: E402

_PDF = Path(__file__).resolve().parents[1] / "fixtures" / "synthetic" / "risky_terms.pdf"


def _data_dir(tmp_path: Path) -> Path:
    data = tmp_path / "data"
    (data / "development").mkdir(parents=True)
    shutil.copy(_PDF, data / "development" / "S01.pdf")
    (data / "collection.csv").write_text(
        "id,bucket,split,name,url,format,length,notes\n"
        "S01,synthetic,development,One,,pdf,1,\n"
        "S02,synthetic,development,Two,,pdf,1,\n",
        encoding="utf-8",
    )
    (data / "questions.csv").write_text(
        "contract_id,question_id,question,type,expected_answer,key_phrases,source_clause_or_page\n"
        "S01,S01_q1,Does the agreement renew?,yes_no,Yes,renew,1\n"
        "S01,S01_q2,What is the governing law?,fact,Law,law,1\n",
        encoding="utf-8",
    )
    return data


@pytest.mark.integration
def test_interrupted_run_resumes_and_a_second_run_is_possible(
    test_cfg: object, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data, out = _data_dir(tmp_path), tmp_path / "out"
    asked: list[str] = []
    real_ask = eval_real.execute_ask
    fail_on = {"What is the governing law?"}

    def fake_ask(doc_id, question, **kwargs):
        asked.append(question)
        if question in fail_on:
            raise KeyboardInterrupt
        return real_ask(doc_id, question, **kwargs)

    monkeypatch.setattr(eval_real, "execute_ask", fake_ask)
    monkeypatch.setattr(eval_real, "ask_with_retry", lambda ask: ask())
    monkeypatch.setattr(eval_real, "check_preconditions", lambda *a, **k: ("abc", False))

    def run() -> dict:
        return eval_real.run_eval(
            split="development", allow_dirty=False, data_dir=data, output_dir=out, provider_override="fake"
        )

    with pytest.raises(KeyboardInterrupt):
        run()
    checkpoint = out / "real_contracts_development_partial.json"
    assert checkpoint.exists()

    fail_on.clear()
    asked.clear()
    payload = run()["payload"]
    assert asked == ["What is the governing law?"], "the saved answer must not be asked again"
    assert [q["question_id"] for q in payload["questions"]] == ["S01_q1", "S01_q2"]
    assert [c["id"] for c in payload["contracts_not_run"]] == ["S02"]
    assert not checkpoint.exists()

    asked.clear()
    again = run()["payload"]
    assert len(asked) == 2
    assert again["summary"]["overall"]["failures"] == 0


@pytest.mark.integration
def test_unanswered_question_keeps_the_checkpoint(
    test_cfg: object, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data, out = _data_dir(tmp_path), tmp_path / "out"

    def down(*_a: object, **_k: object) -> SimpleNamespace:
        raise RuntimeError("provider down")

    monkeypatch.setattr(eval_real, "execute_ask", down)
    monkeypatch.setattr(eval_real, "ask_with_retry", lambda ask: ask())
    monkeypatch.setattr(eval_real, "check_preconditions", lambda *a, **k: ("abc", False))
    payload = eval_real.run_eval(
        split="development", allow_dirty=False, data_dir=data, output_dir=out, provider_override="fake"
    )["payload"]
    assert payload["summary"]["overall"]["not_answered"] == 2
    assert payload["summary"]["overall"]["key_phrase_hit_rate"] is None
    assert (out / "real_contracts_development_partial.json").exists()
