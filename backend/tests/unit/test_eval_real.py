"""Unit tests for eval/eval_real.py (REAL-1)."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[3]
_EVAL_DIR = _REPO_ROOT / "eval"
if str(_EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(_EVAL_DIR))

import eval_real  # noqa: E402


@pytest.mark.unit
def test_load_collection_manifest_and_lookup(tmp_path: Path) -> None:
    """Manifest CSV maps each synthetic contract ID to its bucket, split, and name."""
    csv_path = tmp_path / "collection.csv"
    csv_path.write_text(
        "id,bucket,split,name,url,format,length,notes\n"
        "S01,commercial,development,Synthetic Alpha Agreement,https://example.com/s01.pdf,pdf,2,fixture 1\n"
        "S02,privacy,held_out,Synthetic Beta Addendum,https://example.com/s02.pdf,pdf,3,fixture 2\n",
        encoding="utf-8",
    )

    manifest = eval_real.load_collection_manifest(csv_path)
    assert set(manifest.keys()) == {"S01", "S02"}
    assert manifest["S01"].bucket == "commercial"
    assert manifest["S01"].split == "development"
    assert manifest["S01"].name == "Synthetic Alpha Agreement"
    assert manifest["S02"].bucket == "privacy"
    assert manifest["S02"].split == "held_out"
    assert manifest["S02"].name == "Synthetic Beta Addendum"


@pytest.mark.unit
def test_load_questions_csv_parses_two_synthetic_fixtures(tmp_path: Path) -> None:
    """Questions CSV parses all 4 types and semicolon-separated key phrases."""
    q_path = tmp_path / "questions.csv"
    q_path.write_text(
        "contract_id,question_id,question,type,expected_answer,key_phrases,source_clause_or_page\n"
        "S01,S01-Q1,What is the notice period?,fact,30 days written notice.,30 days;written notice,Clause 1\n"
        "S01,S01-Q2,Does it auto-renew?,yes_no,Yes annually.,yes;annually,Clause 2\n"
        "S02,S02-Q1,What is the late fee?,unanswerable,Not specified.,,N/A\n"
        "S02,S02-Q2,Is liability capped at $1M?,near_miss,The contract does not cap liability at $1M.,,Clause 3\n",
        encoding="utf-8",
    )

    questions = eval_real.load_questions_csv(q_path)
    assert len(questions) == 4
    assert questions[0].contract_id == "S01"
    assert questions[0].type == "fact"
    assert questions[0].key_phrases == ["30 days", "written notice"]
    assert questions[2].type == "unanswerable"
    assert questions[2].key_phrases == []
    assert questions[3].type == "near_miss"


@pytest.mark.unit
def test_load_questions_csv_rejects_invalid_type(tmp_path: Path) -> None:
    """Invalid question type raises ValueError."""
    q_path = tmp_path / "questions.csv"
    q_path.write_text(
        "contract_id,question_id,question,type,expected_answer,key_phrases,source_clause_or_page\n"
        "S01,S01-Q1,Test?,bogus_type,Answer,phrase,Clause 1\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="invalid type"):
        eval_real.load_questions_csv(q_path)


@pytest.mark.unit
def test_key_phrase_matching_case_and_whitespace_insensitive() -> None:
    """Key-phrase matching normalizes case and internal whitespace."""
    answer = "The   party may terminate with  THIRTY   DAYS   prior   Written\nNotice."
    hits, total = eval_real.match_key_phrases(answer, ["thirty days", "written notice", "missing phrase"])
    assert hits == 2
    assert total == 3

    empty_hits, empty_total = eval_real.match_key_phrases(answer, [])
    assert (empty_hits, empty_total) == (0, 0)


@pytest.mark.unit
def test_auto_flag_unanswerable_and_near_miss() -> None:
    """Unanswerable and near_miss questions are auto-flagged iff they did not abstain."""
    assert eval_real.compute_auto_flag("unanswerable", abstained=False) == "did_not_abstain"
    assert eval_real.compute_auto_flag("near_miss", abstained=False) == "did_not_abstain"
    assert eval_real.compute_auto_flag("unanswerable", abstained=True) == ""
    assert eval_real.compute_auto_flag("near_miss", abstained=True) == ""
    assert eval_real.compute_auto_flag("fact", abstained=False) == ""


@pytest.mark.unit
def test_dirty_tree_refusal_and_allow_dirty(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Dirty tree refuses without --allow-dirty and proceeds with --allow-dirty."""
    monkeypatch.setattr(eval_real, "get_git_commit_hash", lambda repo_root=None: "abc123")
    monkeypatch.setattr(eval_real, "is_git_dirty", lambda repo_root=None: True)

    with pytest.raises(SystemExit) as exc_info:
        eval_real.check_preconditions("development", allow_dirty=False, data_dir=tmp_path)
    assert exc_info.value.code == 1
    assert "dirty" in capsys.readouterr().err.lower()

    commit, dirty = eval_real.check_preconditions("development", allow_dirty=True, data_dir=tmp_path)
    assert commit == "abc123"
    assert dirty is True


@pytest.mark.unit
def test_held_out_lock_refusal_and_unlock(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """held_out and all splits refuse when HELD_OUT_LOCKED is absent, and pass when present."""
    monkeypatch.setattr(eval_real, "get_git_commit_hash", lambda repo_root=None: "abc123")
    monkeypatch.setattr(eval_real, "is_git_dirty", lambda repo_root=None: False)

    for sp in ("held_out", "all"):
        with pytest.raises(SystemExit) as exc_info:
            eval_real.check_preconditions(sp, allow_dirty=False, data_dir=tmp_path)
        assert exc_info.value.code == 1
        assert "Create this file to confirm the commit is frozen." in capsys.readouterr().err

    (tmp_path / "HELD_OUT_LOCKED").write_text("locked\n", encoding="utf-8")
    commit, dirty = eval_real.check_preconditions("held_out", allow_dirty=False, data_dir=tmp_path)
    assert commit == "abc123"
    assert dirty is False


def _result(status: str, **extra: object) -> dict:
    return {
        "type": "fact", "bucket": "b", "status": status, "key_phrases_hit": 0, "key_phrases_total": 1,
        "first_pass_citation_valid": False, "citation_valid": False, "abstained": False, "latency_ms": 1.0,
        **extra,
    }


@pytest.mark.unit
def test_model_outages_are_counted_but_left_out_of_rates() -> None:
    good = _result("answered", key_phrases_hit=1, first_pass_citation_valid=True, citation_valid=True)
    outages = [_result(s) for s in ("error", "retrieve_only", "empty_response")]
    overall = eval_real.compute_summary([], [good, *outages])["overall"]
    assert (overall["questions"], overall["answered"], overall["not_answered"]) == (4, 1, 3)
    assert overall["key_phrase_hit_rate"] == 1.0
    assert overall["final_citation_validity"] == 1.0


@pytest.mark.unit
def test_wrong_answers_still_count_against_the_rates() -> None:
    good = _result("answered", key_phrases_hit=1, citation_valid=True)
    overall = eval_real.compute_summary([], [good, _result("answered")])["overall"]
    assert overall["key_phrase_hit_rate"] == 0.5
    assert overall["final_citation_validity"] == 0.5


@pytest.mark.unit
def test_missing_contracts_are_reported_for_the_chosen_split_only() -> None:
    def entry(cid: str, split: str) -> eval_real.ContractManifestEntry:
        return eval_real.ContractManifestEntry(cid, "b", split, cid, "", "pdf", "1", "")

    manifest = {c: entry(c, s) for c, s in (("A", "development"), ("B", "development"), ("H", "held_out"))}
    missing = eval_real.find_missing_contracts(manifest, {"A"}, "development")
    assert [(m["id"], m["status"]) for m in missing] == [("B", "not_run")]


@pytest.mark.unit
def test_checkpoint_is_used_only_for_the_same_setup(tmp_path: Path) -> None:
    path = tmp_path / "partial.json"
    saved = {"identity": {"git_commit": "a"}, "contracts": {}, "questions": {"q1": {"status": "answered"}}}
    eval_real.save_checkpoint(path, saved)
    assert eval_real.load_checkpoint(path, {"git_commit": "a"}) == saved
    assert eval_real.load_checkpoint(path, {"git_commit": "b"})["questions"] == {}
    path.write_text("{broken", encoding="utf-8")
    assert eval_real.load_checkpoint(path, {"git_commit": "a"})["questions"] == {}


@pytest.mark.unit
def test_ask_with_retry_retries_outages_and_returns_the_answer() -> None:
    waits: list[float] = []
    replies: list[object] = [RuntimeError("503"), SimpleNamespace(status="retrieve_only"), SimpleNamespace(status="answered")]

    def ask() -> object:
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    assert eval_real.ask_with_retry(ask, sleep=waits.append).status == "answered"
    assert waits == [30.0, 60.0]


@pytest.mark.unit
def test_ask_with_retry_reports_the_last_failure() -> None:
    res = eval_real.ask_with_retry(lambda: SimpleNamespace(status="empty_response"), sleep=lambda _s: None)
    assert res.status == "empty_response"
    with pytest.raises(RuntimeError):
        eval_real.ask_with_retry(lambda: (_ for _ in ()).throw(RuntimeError("down")), sleep=lambda _s: None)
