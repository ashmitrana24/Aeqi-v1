"""Unseen real-contract evaluation harness (REAL-1).

Processes PDFs from data/real_contracts/{development,held_out}/ through the
same parsing, forensics, and risk pipeline as a real upload, then runs each
question from questions.csv through the production Ask pipeline.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import hashlib
import json
import logging
import statistics
import subprocess
import sys
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Ensure backend/src is on sys.path when invoked from repo root
_REPO_ROOT = Path(__file__).resolve().parent.parent
_BACKEND_SRC = _REPO_ROOT / "backend" / "src"
if str(_BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(_BACKEND_SRC))

from clauseguard.ask.answer import execute_ask, is_abstention_answer, prompt_hash
from clauseguard.config import get_settings
from clauseguard.db.models import (
    Clause,
    Document,
    FindingRow,
    Page,
    RiskSummaryRow,
    User,
)
from clauseguard.db.session import get_session
from clauseguard.llm import get_provider
from clauseguard.parsing import PARSER_VERSION
from clauseguard.storage.file_store import FileStore
from clauseguard.worker.processor import _execute_parsing
from sqlalchemy import delete, select

logger = logging.getLogger("eval_real")

VALID_SPLITS = ("development", "held_out", "all")
VALID_QUESTION_TYPES = ("fact", "yes_no", "unanswerable", "near_miss")
HELD_OUT_LOCK_FILENAME = "HELD_OUT_LOCKED"
HELD_OUT_LOCK_MESSAGE = "Create this file to confirm the commit is frozen."

# The model gave no usable answer. These are outages, not wrong answers: they are
# retried, counted separately, and left out of every rate.
NOT_ANSWERED_STATUSES = ("error", "retrieve_only", "empty_response")


@dataclass(frozen=True)
class ContractManifestEntry:
    """Single row from collection.csv."""

    id: str
    bucket: str
    split: str
    name: str
    url: str
    format: str
    length: str
    notes: str


@dataclass(frozen=True)
class QuestionEntry:
    """Single row from questions.csv."""

    contract_id: str
    question_id: str
    question: str
    type: str
    expected_answer: str
    key_phrases: list[str]
    source_clause_or_page: str


def get_git_commit_hash(repo_root: Path | None = None) -> str:
    """Return the current HEAD git commit hash, or 'unknown'."""
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root) if repo_root else None,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (subprocess.SubprocessError, OSError):
        return "unknown"


def is_git_dirty(repo_root: Path | None = None) -> bool:
    """Return True if the working tree has uncommitted or untracked changes."""
    try:
        out = subprocess.check_output(
            ["git", "status", "--porcelain"],
            cwd=str(repo_root) if repo_root else None,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return bool(out)
    except (subprocess.SubprocessError, OSError):
        return False


def get_system_prompt_hash() -> str:
    """Hash of the system prompt and answer rules (one source: ask.answer.prompt_hash)."""
    return prompt_hash()


def check_preconditions(
    split: str,
    allow_dirty: bool,
    data_dir: Path,
    repo_root: Path | None = None,
) -> tuple[str, bool]:
    """Validate dirty-tree and held-out lock preconditions.

    Returns (git_commit, git_dirty) on success; raises SystemExit(1) on refusal.
    """
    if split not in VALID_SPLITS:
        raise ValueError(f"Invalid split {split!r}; expected one of {VALID_SPLITS}")

    git_commit = get_git_commit_hash(repo_root)
    git_dirty = is_git_dirty(repo_root)

    if git_dirty and not allow_dirty:
        print(
            "Refusing to run on a dirty git working tree. "
            "Commit your changes or pass --allow-dirty.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    if split in ("held_out", "all"):
        lock_file = data_dir / HELD_OUT_LOCK_FILENAME
        if not lock_file.exists():
            print(HELD_OUT_LOCK_MESSAGE, file=sys.stderr)
            raise SystemExit(1)

    return git_commit, git_dirty


def load_collection_manifest(csv_path: Path) -> dict[str, ContractManifestEntry]:
    """Load collection.csv and return a mapping of contract id -> ContractManifestEntry."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Manifest file not found: {csv_path}")

    manifest: dict[str, ContractManifestEntry] = {}
    with open(csv_path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        required = {"id", "bucket", "split", "name"}
        fieldnames = set(reader.fieldnames or [])
        missing = required - fieldnames
        if missing:
            raise ValueError(f"collection.csv missing required columns: {sorted(missing)}")

        for row in reader:
            cid = (row.get("id") or "").strip()
            if not cid:
                continue
            manifest[cid] = ContractManifestEntry(
                id=cid,
                bucket=(row.get("bucket") or "").strip(),
                split=(row.get("split") or "").strip(),
                name=(row.get("name") or "").strip(),
                url=(row.get("url") or "").strip(),
                format=(row.get("format") or "").strip(),
                length=(row.get("length") or "").strip(),
                notes=(row.get("notes") or "").strip(),
            )
    return manifest


def parse_key_phrases(raw: str) -> list[str]:
    """Parse semicolon-separated key phrases, dropping empty entries."""
    if not raw:
        return []
    return [p.strip() for p in raw.split(";") if p.strip()]


def normalize_for_phrase_match(text: str) -> str:
    """Collapse whitespace and lowercase for case/whitespace-insensitive matching."""
    return " ".join(text.split()).lower()


def match_key_phrases(answer_text: str, key_phrases: list[str]) -> tuple[int, int]:
    """Return (key_phrases_hit, key_phrases_total) using case/whitespace-insensitive matching."""
    if not key_phrases:
        return 0, 0
    norm_answer = normalize_for_phrase_match(answer_text)
    hits = sum(1 for phrase in key_phrases if normalize_for_phrase_match(phrase) in norm_answer)
    return hits, len(key_phrases)


def compute_auto_flag(question_type: str, abstained: bool) -> str:
    """Auto-flag unanswerable/near_miss questions that did not abstain."""
    if question_type in ("unanswerable", "near_miss") and not abstained:
        return "did_not_abstain"
    return ""


def load_questions_csv(csv_path: Path) -> list[QuestionEntry]:
    """Load questions.csv into a list of QuestionEntry objects."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Questions file not found: {csv_path}")

    questions: list[QuestionEntry] = []
    with open(csv_path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        required = {
            "contract_id",
            "question_id",
            "question",
            "type",
            "expected_answer",
            "key_phrases",
            "source_clause_or_page",
        }
        fieldnames = set(reader.fieldnames or [])
        missing = required - fieldnames
        if missing:
            raise ValueError(f"questions.csv missing required columns: {sorted(missing)}")

        for row in reader:
            cid = (row.get("contract_id") or "").strip()
            qid = (row.get("question_id") or "").strip()
            if not cid or not qid:
                continue
            q_type = (row.get("type") or "").strip().lower()
            if q_type not in VALID_QUESTION_TYPES:
                raise ValueError(
                    f"Question {qid} has invalid type {q_type!r}; expected one of {VALID_QUESTION_TYPES}"
                )
            questions.append(
                QuestionEntry(
                    contract_id=cid,
                    question_id=qid,
                    question=(row.get("question") or "").strip(),
                    type=q_type,
                    expected_answer=(row.get("expected_answer") or "").strip(),
                    key_phrases=parse_key_phrases(row.get("key_phrases") or ""),
                    source_clause_or_page=(row.get("source_clause_or_page") or "").strip(),
                )
            )
    return questions


def discover_split_pdfs(data_dir: Path, split: str) -> list[tuple[str, str, Path]]:
    """Return sorted list of (contract_id, split_name, pdf_path) for the chosen split."""
    splits_to_scan = ["development", "held_out"] if split == "all" else [split]
    discovered: list[tuple[str, str, Path]] = []
    for sp in splits_to_scan:
        sp_dir = data_dir / sp
        if not sp_dir.exists():
            continue
        for pdf_path in sorted(sp_dir.glob("*.pdf")):
            discovered.append((pdf_path.stem, sp, pdf_path))
    return discovered


def _get_or_create_eval_user(session: Any) -> uuid.UUID:
    """Return a deterministic evaluation User ID in the database."""
    email = "eval_real@clauseguard.local"
    existing = session.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if existing is not None:
        return existing.id
    user = User(
        id=uuid.uuid4(),
        email=email,
        password_hash="eval_not_for_login",
        full_name="REAL-1 Eval",
    )
    session.add(user)
    session.flush()
    return user.id


def _create_document_record(
    pdf_bytes: bytes,
    filename: str,
    store: FileStore,
) -> uuid.UUID:
    """Persist PDF bytes to FileStore and create a Document row."""
    sha = hashlib.sha256(pdf_bytes).hexdigest()
    storage_key = store.save(pdf_bytes, sha)
    doc_id = uuid.uuid4()
    with get_session() as session:
        user_id = _get_or_create_eval_user(session)
        _delete_previous_eval_document(session, user_id, sha)
        doc = Document(
            id=doc_id,
            user_id=user_id,
            sha256=sha,
            original_filename=filename,
            size_bytes=len(pdf_bytes),
            storage_key=storage_key,
        )
        session.add(doc)
    return doc_id


def _delete_previous_eval_document(session: Any, user_id: uuid.UUID, sha256: str) -> None:
    """Remove this evaluation user's earlier copy of a file so it can be processed afresh."""
    for doc in session.execute(
        select(Document).where(Document.user_id == user_id, Document.sha256 == sha256)
    ).scalars():
        session.execute(delete(Document).where(Document.id == doc.id))
    session.flush()


def is_answered(question_result: dict[str, Any]) -> bool:
    """True when the model produced an answer (right, wrong or an abstention)."""
    return question_result.get("status") not in NOT_ANSWERED_STATUSES


def find_missing_contracts(
    manifest: dict[str, ContractManifestEntry],
    present_ids: set[str],
    split: str,
) -> list[dict[str, str]]:
    """List contracts the manifest assigns to the split that have no PDF on disk."""
    splits = ("development", "held_out") if split == "all" else (split,)
    return [
        {"id": e.id, "bucket": e.bucket, "split": e.split, "name": e.name, "status": "not_run", "notes": e.notes}
        for e in sorted(manifest.values(), key=lambda e: e.id)
        if e.split in splits and e.id not in present_ids
    ]


def load_checkpoint(path: Path, identity: dict[str, Any]) -> dict[str, Any]:
    """Return saved progress, or empty progress if it came from a different setup."""
    empty: dict[str, Any] = {"identity": identity, "contracts": {}, "questions": {}}
    if not path.exists():
        return empty
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        logger.warning("Ignoring unreadable checkpoint %s", path)
        return empty
    if data.get("identity") != identity:
        logger.warning("Ignoring checkpoint %s: commit, prompt, model or questions changed", path)
        return empty
    return data


def save_checkpoint(path: Path, checkpoint: dict[str, Any]) -> None:
    """Write progress atomically so an interrupted run never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(checkpoint, indent=2), encoding="utf-8")
    tmp.replace(path)


def ask_with_retry(
    ask: Callable[[], Any],
    *,
    attempts: int = 3,
    wait_seconds: float = 30.0,
    sleep: Callable[[float], None] = time.sleep,
) -> Any:
    """Call ``ask`` until the model answers. The last failed result or error is returned or raised."""
    for attempt in range(1, attempts + 1):
        try:
            res = ask()
            if res.status not in NOT_ANSWERED_STATUSES or attempt == attempts:
                return res
            logger.warning("No answer (%s), attempt %d of %d", res.status, attempt, attempts)
        except Exception as exc:
            if attempt == attempts:
                raise
            logger.warning("Ask failed (%s), attempt %d of %d", exc, attempt, attempts)
        sleep(wait_seconds * attempt)
    raise ValueError("attempts must be at least 1")


def write_answers_review_csv(path: Path, question_results: list[dict[str, Any]]) -> None:
    """Write answers_review_<split>_<timestamp>.csv with a blank human_grade column."""
    fieldnames = [
        "contract_id",
        "question_id",
        "bucket",
        "type",
        "question",
        "expected_answer",
        "status",
        "answer_text",
        "cited_clause_ids",
        "first_pass_citation_valid",
        "citation_valid",
        "retried",
        "abstained",
        "key_phrases_hit",
        "key_phrases_total",
        "auto_flag",
        "human_grade",
    ]
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for q in question_results:
            writer.writerow({
                "contract_id": q["contract_id"],
                "question_id": q["question_id"],
                "bucket": q["bucket"],
                "type": q["type"],
                "question": q["question"],
                "expected_answer": q["expected_answer"],
                "status": q.get("status", ""),
                "answer_text": q["answer_text"],
                "cited_clause_ids": ";".join(str(c) for c in q.get("cited_clause_ids", [])),
                "first_pass_citation_valid": q["first_pass_citation_valid"],
                "citation_valid": q["citation_valid"],
                "retried": q["retried"],
                "abstained": q["abstained"],
                "key_phrases_hit": q["key_phrases_hit"],
                "key_phrases_total": q["key_phrases_total"],
                "auto_flag": q.get("auto_flag", ""),
                "human_grade": q.get("human_grade", ""),
            })


def write_findings_review_csv(path: Path, contract_profiles: list[dict[str, Any]]) -> None:
    """Write findings_review_<split>_<timestamp>.csv with a blank human_verdict column."""
    fieldnames = [
        "contract",
        "bucket",
        "severity",
        "type",
        "page",
        "clause_ref",
        "evidence_snippet",
        "explanation",
        "confidence",
        "human_verdict",
    ]
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for c in contract_profiles:
            for f in c.get("forensic_findings", []):
                writer.writerow({
                    "contract": c["id"],
                    "bucket": c["bucket"],
                    "severity": f.get("severity", ""),
                    "type": f.get("type", ""),
                    "page": f.get("page", ""),
                    "clause_ref": f.get("clause_ref", ""),
                    "evidence_snippet": f.get("evidence", ""),
                    "explanation": f.get("explanation", ""),
                    "confidence": f.get("confidence", ""),
                    "human_verdict": "",
                })


def _safe_rate(num: float, den: float) -> float | None:
    return round(num / den, 4) if den else None


def _summarize_questions(all_qs: list[dict[str, Any]]) -> dict[str, Any]:
    qs = [q for q in all_qs if is_answered(q)]
    kp_hits = sum(q.get("key_phrases_hit", 0) for q in qs)
    kp_total = sum(q.get("key_phrases_total", 0) for q in qs)
    first_valid = sum(1 for q in qs if q.get("first_pass_citation_valid"))
    final_valid = sum(1 for q in qs if q.get("citation_valid"))
    abst_targets = [q for q in qs if q.get("type") in ("unanswerable", "near_miss")]
    abst_hits = sum(1 for q in abst_targets if q.get("abstained"))
    all_abst_hits = sum(1 for q in qs if q.get("abstained"))
    latencies = [float(q["latency_ms"]) for q in qs if q.get("latency_ms") is not None]
    return {
        "questions": len(all_qs),
        "answered": len(qs),
        "not_answered": len(all_qs) - len(qs),
        "key_phrase_hit_rate": _safe_rate(kp_hits, kp_total),
        "first_pass_citation_validity": _safe_rate(first_valid, len(qs)),
        "final_citation_validity": _safe_rate(final_valid, len(qs)),
        "abstention_rate_unanswerable_near_miss": _safe_rate(abst_hits, len(abst_targets)),
        "abstention_rate_all": _safe_rate(all_abst_hits, len(qs)),
        "median_latency_ms": round(statistics.median(latencies), 1) if latencies else None,
    }


def compute_summary(
    contract_profiles: list[dict[str, Any]],
    question_results: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute summary metrics overall, by bucket, and by question type."""
    total_contracts = len(contract_profiles)
    total_failures = sum(1 for c in contract_profiles if c.get("status") != "ok")
    total_empty = sum(1 for c in contract_profiles if c.get("empty_extraction"))
    total_flags = sum(len(c.get("forensic_findings", [])) for c in contract_profiles)

    overall = {
        "contracts": total_contracts,
        "failures": total_failures,
        "empty_extractions": total_empty,
        "forensic_flags_total": total_flags,
        "forensic_flags_per_contract": _safe_rate(total_flags, total_contracts),
        **_summarize_questions(question_results),
    }

    buckets = sorted({c["bucket"] for c in contract_profiles} | {q["bucket"] for q in question_results})
    by_bucket: dict[str, Any] = {}
    for b in buckets:
        b_contracts = [c for c in contract_profiles if c["bucket"] == b]
        b_questions = [q for q in question_results if q["bucket"] == b]
        b_flags = sum(len(c.get("forensic_findings", [])) for c in b_contracts)
        by_bucket[b] = {
            "contracts": len(b_contracts),
            "failures": sum(1 for c in b_contracts if c.get("status") != "ok"),
            "empty_extractions": sum(1 for c in b_contracts if c.get("empty_extraction")),
            "forensic_flags_per_contract": _safe_rate(b_flags, len(b_contracts)),
            **_summarize_questions(b_questions),
        }

    q_types = sorted({q["type"] for q in question_results})
    by_question_type: dict[str, Any] = {}
    for qt in q_types:
        qt_questions = [q for q in question_results if q["type"] == qt]
        by_question_type[qt] = _summarize_questions(qt_questions)

    return {
        "overall": overall,
        "by_bucket": by_bucket,
        "by_question_type": by_question_type,
    }


def _fmt_pct(val: float | None) -> str:
    return f"{val * 100:.1f}%" if val is not None else "n/a"


def _fmt_num(val: float | None) -> str:
    return f"{val:.2f}" if val is not None else "n/a"


def format_summary_table(summary: dict[str, Any]) -> str:
    """Format summary tables by bucket and question type for console output."""
    lines: list[str] = []
    ov = summary["overall"]
    lines.append("=== REAL-1 Summary (Overall) ===")
    lines.append(
        f"Contracts: {ov['contracts']} | Failures: {ov['failures']} | "
        f"Empty extractions: {ov['empty_extractions']} | "
        f"Forensic flags/contract: {_fmt_num(ov['forensic_flags_per_contract'])}"
    )
    lines.append(
        f"Questions: {ov['questions']} | Answered: {ov['answered']} | "
        f"Not answered (excluded from rates): {ov['not_answered']}"
    )
    lines.append(
        f"Key-phrase hit: {_fmt_pct(ov['key_phrase_hit_rate'])} | "
        f"1st-pass cite: {_fmt_pct(ov['first_pass_citation_validity'])} | "
        f"Final cite: {_fmt_pct(ov['final_citation_validity'])} | "
        f"Unans/NearMiss abst: {_fmt_pct(ov['abstention_rate_unanswerable_near_miss'])} | "
        f"Median latency: {ov['median_latency_ms'] if ov['median_latency_ms'] is not None else 'n/a'} ms"
    )
    lines.append("")
    lines.append("=== By Bucket ===")
    lines.append(
        f"{'Bucket':<18} {'Qs':>4} {'KPHit':>7} {'1stCite':>8} {'FinCite':>8} {'Abst(U/NM)':>11} {'MedMs':>7} {'Fail':>5} {'Empty':>6} {'Flags/Doc':>10}"
    )
    for b, m in summary["by_bucket"].items():
        med = f"{m['median_latency_ms']:.0f}" if m["median_latency_ms"] is not None else "n/a"
        lines.append(
            f"{b:<18} {m['questions']:>4} {_fmt_pct(m['key_phrase_hit_rate']):>7} "
            f"{_fmt_pct(m['first_pass_citation_validity']):>8} {_fmt_pct(m['final_citation_validity']):>8} "
            f"{_fmt_pct(m['abstention_rate_unanswerable_near_miss']):>11} {med:>7} "
            f"{m['failures']:>5} {m['empty_extractions']:>6} {_fmt_num(m['forensic_flags_per_contract']):>10}"
        )
    lines.append("")
    lines.append("=== By Question Type ===")
    lines.append(
        f"{'Type':<18} {'Qs':>4} {'KPHit':>7} {'1stCite':>8} {'FinCite':>8} {'Abst':>8} {'MedMs':>7}"
    )
    for qt, m in summary["by_question_type"].items():
        med = f"{m['median_latency_ms']:.0f}" if m["median_latency_ms"] is not None else "n/a"
        lines.append(
            f"{qt:<18} {m['questions']:>4} {_fmt_pct(m['key_phrase_hit_rate']):>7} "
            f"{_fmt_pct(m['first_pass_citation_validity']):>8} {_fmt_pct(m['final_citation_validity']):>8} "
            f"{_fmt_pct(m['abstention_rate_all']):>8} {med:>7}"
        )
    return "\n".join(lines)


def _reusable_document_id(saved_profile: dict[str, Any] | None, pdf_bytes: bytes) -> uuid.UUID | None:
    """Return the saved document's ID if it still exists and is the same file."""
    if not saved_profile or saved_profile.get("status") != "ok" or not saved_profile.get("document_id"):
        return None
    doc_id = uuid.UUID(saved_profile["document_id"])
    with get_session() as session:
        doc = session.get(Document, doc_id)
        if doc is None or doc.sha256 != hashlib.sha256(pdf_bytes).hexdigest():
            return None
    return doc_id


def run_eval(
    *,
    split: str,
    allow_dirty: bool,
    data_dir: Path,
    output_dir: Path,
    contract_timeout_seconds: float = 120.0,
    provider_override: str | None = None,
    repo_root: Path | None = None,
    delay_seconds: float = 0.0,
    resume: bool = True,
) -> dict[str, Any]:
    """Run the real-contract evaluation harness end to end.

    Progress is saved after every contract and question. A later run with the same
    commit, prompt, model and questions continues from there and asks again only the
    questions the model did not answer.
    """
    root = repo_root or _REPO_ROOT
    git_commit, git_dirty = check_preconditions(split, allow_dirty, data_dir, repo_root=root)

    cfg = get_settings()
    if provider_override:
        cfg = cfg.model_copy(update={"llm_provider": provider_override})

    manifest = load_collection_manifest(data_dir / "collection.csv")
    questions = load_questions_csv(data_dir / "questions.csv")
    questions_by_contract: dict[str, list[QuestionEntry]] = {}
    for q in questions:
        questions_by_contract.setdefault(q.contract_id, []).append(q)

    pdfs = discover_split_pdfs(data_dir, split)
    run_id = str(uuid.uuid4())
    now_utc = datetime.now(UTC)
    timestamp = now_utc.strftime("%Y%m%dT%H%M%SZ")

    store = FileStore(cfg.storage_dir)
    provider = get_provider(cfg)

    identity = {
        "split": split,
        "git_commit": git_commit,
        "git_dirty": git_dirty,
        "parser_version": PARSER_VERSION,
        "provider": cfg.llm_provider,
        "model": cfg.llm_model,
        "system_prompt_hash": get_system_prompt_hash(),
        "questions_sha256": hashlib.sha256((data_dir / "questions.csv").read_bytes()).hexdigest(),
    }
    checkpoint_path = output_dir / f"real_contracts_{split}_partial.json"
    checkpoint = load_checkpoint(checkpoint_path, identity) if resume else {
        "identity": identity, "contracts": {}, "questions": {},
    }

    missing_contracts = find_missing_contracts(manifest, {p[0] for p in pdfs}, split)
    for m in missing_contracts:
        logger.warning("Contract %s not run: no PDF on disk", m["id"])

    contract_profiles: list[dict[str, Any]] = []
    question_results: list[dict[str, Any]] = []

    for cid, sp_name, pdf_path in pdfs:
        entry = manifest.get(cid)
        bucket = entry.bucket if entry else "unknown"
        name = entry.name if entry else pdf_path.name

        t_proc0 = time.perf_counter()
        doc_id: uuid.UUID | None = None
        proc_status = "ok"
        proc_error: str | None = None
        saved_profile = checkpoint["contracts"].get(cid)

        try:
            pdf_bytes = pdf_path.read_bytes()
            doc_id = _reusable_document_id(saved_profile, pdf_bytes)
            if doc_id is None:
                saved_profile = None
                # Saved answers cite clause IDs of the old copy, so they go with it.
                for q in questions_by_contract.get(cid, []):
                    checkpoint["questions"].pop(q.question_id, None)
                doc_id = _create_document_record(pdf_bytes, pdf_path.name, store)
                job_id = uuid.uuid4()
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                    fut = pool.submit(_execute_parsing, doc_id, job_id, store, cfg)
                    fut.result(timeout=contract_timeout_seconds)
        except concurrent.futures.TimeoutError:
            proc_status = "timeout"
            proc_error = f"Processing timed out after {contract_timeout_seconds}s"
            logger.error("Timeout processing %s", cid)
        except Exception as exc:  # noqa: BLE001
            proc_status = "failed"
            proc_error = str(exc)
            logger.error("Failed processing %s: %s", cid, exc)

        processing_time_ms = round((time.perf_counter() - t_proc0) * 1000.0, 2)

        if proc_status != "ok" or doc_id is None:
            contract_profiles.append({
                "id": cid,
                "bucket": bucket,
                "split": sp_name,
                "name": name,
                "status": proc_status,
                "error": proc_error,
                "pages": 0,
                "characters_extracted": 0,
                "empty_extraction": True,
                "clause_count": 0,
                "clauses_per_page": 0.0,
                "processing_time_ms": processing_time_ms,
                "findings_by_severity": {},
                "findings_by_type": {},
                "risk_score": None,
                "risk_band": None,
                "forensic_findings": [],
            })
            continue

        with get_session() as session:
            doc_row = session.get(Document, doc_id)
            pages = session.execute(select(Page).where(Page.document_id == doc_id)).scalars().all()
            clauses = session.execute(select(Clause).where(Clause.document_id == doc_id)).scalars().all()
            findings = session.execute(select(FindingRow).where(FindingRow.document_id == doc_id)).scalars().all()
            risk_row = session.execute(
                select(RiskSummaryRow).where(RiskSummaryRow.document_id == doc_id)
            ).scalar_one_or_none()

            page_count = doc_row.page_count if doc_row and doc_row.page_count else len(pages)
            chars_extracted = sum(p.char_count for p in pages)
            empty_extraction = bool((doc_row and doc_row.needs_ocr) or chars_extracted == 0)
            clause_count = len(clauses)
            clauses_per_page = round(clause_count / page_count, 2) if page_count > 0 else 0.0

            findings_by_severity: dict[str, int] = {}
            findings_by_type: dict[str, int] = {}
            forensic_findings: list[dict[str, Any]] = []
            for f in findings:
                sev = str(f.severity)
                ftype = str(f.type)
                findings_by_severity[sev] = findings_by_severity.get(sev, 0) + 1
                findings_by_type[ftype] = findings_by_type.get(ftype, 0) + 1
                if f.module == "pdf_forensics":
                    forensic_findings.append({
                        "module": f.module,
                        "type": ftype,
                        "severity": sev,
                        "page": f.page,
                        "clause_ref": f.clause_ref,
                        "evidence": f.evidence,
                        "explanation": f.explanation,
                        "confidence": f.confidence,
                    })

            contract_profiles.append(saved_profile or {
                "id": cid,
                "document_id": str(doc_id),
                "bucket": bucket,
                "split": sp_name,
                "name": name,
                "status": "ok",
                "error": None,
                "question_count": len(questions_by_contract.get(cid, [])),
                "pages": page_count,
                "characters_extracted": chars_extracted,
                "empty_extraction": empty_extraction,
                "clause_count": clause_count,
                "clauses_per_page": clauses_per_page,
                "processing_time_ms": processing_time_ms,
                "findings_by_severity": findings_by_severity,
                "findings_by_type": findings_by_type,
                "risk_score": risk_row.score if risk_row else None,
                "risk_band": risk_row.band if risk_row else None,
                "forensic_findings": forensic_findings,
            })

            checkpoint["contracts"][cid] = contract_profiles[-1]
            save_checkpoint(checkpoint_path, checkpoint)

            for q in questions_by_contract.get(cid, []):
                saved_answer = checkpoint["questions"].get(q.question_id)
                if saved_answer and is_answered(saved_answer):
                    question_results.append(saved_answer)
                    continue
                if delay_seconds > 0:
                    time.sleep(delay_seconds)
                try:
                    res = ask_with_retry(
                        lambda q=q, doc_id=doc_id: execute_ask(doc_id, q.question, session=session, cfg=cfg, provider=provider)
                    )
                    abstained = (
                        res.status == "insufficient_evidence"
                        or res.verification.kind == "abstention"
                        or is_abstention_answer(res.answer)
                    )
                    kp_hit, kp_total = match_key_phrases(res.answer, q.key_phrases)
                    auto_flag = compute_auto_flag(q.type, abstained)
                    question_results.append({
                        "contract_id": cid,
                        "question_id": q.question_id,
                        "bucket": bucket,
                        "split": sp_name,
                        "question": q.question,
                        "type": q.type,
                        "expected_answer": q.expected_answer,
                        "source_clause_or_page": q.source_clause_or_page,
                        "status": res.status,
                        "error": None,
                        "answer_text": res.answer,
                        "cited_clause_ids": [c.clause_id for c in res.citations if c.clause_id],
                        "verification_result": {
                            "is_grounded": res.verification.is_grounded,
                            "kind": res.verification.kind,
                            "unverified_clause_ids": list(res.verification.unverified_clause_ids),
                            "unverified_quotes": list(res.verification.unverified_quotes),
                            "unverified_monetary_amounts": list(res.verification.unverified_monetary_amounts),
                            "warnings": list(res.verification.warnings),
                        },
                        "first_pass_citation_valid": res.first_pass_citation_valid,
                        "citation_valid": res.verification.is_grounded,
                        "retried": res.retried,
                        "abstained": abstained,
                        "latency_ms": res.latency_ms,
                        "tokens": res.token_count,
                        "key_phrases_hit": kp_hit,
                        "key_phrases_total": kp_total,
                        "auto_flag": auto_flag if res.status not in NOT_ANSWERED_STATUSES else "",
                        "human_grade": "",
                    })
                except Exception as exc:  # noqa: BLE001
                    logger.error("Failed question %s on %s: %s", q.question_id, cid, exc)
                    question_results.append({
                        "contract_id": cid,
                        "question_id": q.question_id,
                        "bucket": bucket,
                        "split": sp_name,
                        "question": q.question,
                        "type": q.type,
                        "expected_answer": q.expected_answer,
                        "source_clause_or_page": q.source_clause_or_page,
                        "status": "error",
                        "error": str(exc),
                        "answer_text": "",
                        "cited_clause_ids": [],
                        "verification_result": {"is_grounded": False, "kind": "error"},
                        "first_pass_citation_valid": False,
                        "citation_valid": False,
                        "retried": False,
                        "abstained": False,
                        "latency_ms": None,
                        "tokens": 0,
                        "key_phrases_hit": 0,
                        "key_phrases_total": len(q.key_phrases),
                        "auto_flag": "",
                        "human_grade": "",
                    })
                checkpoint["questions"][q.question_id] = question_results[-1]
                save_checkpoint(checkpoint_path, checkpoint)
                logger.info("%s %s", q.question_id, question_results[-1]["status"])

    summary = compute_summary(contract_profiles, question_results)

    payload: dict[str, Any] = {
        "run_id": run_id,
        "timestamp": timestamp,
        "split": split,
        "git_commit": git_commit,
        "git_dirty": git_dirty,
        "allow_dirty": allow_dirty,
        "parser_version": PARSER_VERSION,
        "provider": cfg.llm_provider,
        "model": cfg.llm_model,
        "system_prompt_hash": get_system_prompt_hash(),
        "summary": summary,
        "contracts_not_run": missing_contracts,
        "contracts_without_questions": [c["id"] for c in contract_profiles if c["id"] not in questions_by_contract],
        "contracts": contract_profiles,
        "questions": question_results,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / f"real_contracts_{split}_{timestamp}.json"
    answers_csv_path = output_dir / f"answers_review_{split}_{timestamp}.csv"
    findings_csv_path = output_dir / f"findings_review_{split}_{timestamp}.csv"

    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    write_answers_review_csv(answers_csv_path, question_results)
    write_findings_review_csv(findings_csv_path, contract_profiles)
    # Keep the checkpoint while any question is unanswered, so a re-run can finish it.
    if summary["overall"]["not_answered"] == 0 and summary["overall"]["failures"] == 0:
        checkpoint_path.unlink(missing_ok=True)

    return {
        "payload": payload,
        "json_path": json_path,
        "answers_csv_path": answers_csv_path,
        "findings_csv_path": findings_csv_path,
    }


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Unseen real-contract evaluation harness (REAL-1)")
    parser.add_argument(
        "--split",
        choices=list(VALID_SPLITS),
        default="development",
        help="Dataset split to evaluate: development, held_out, or all",
    )
    parser.add_argument(
        "--allow-dirty",
        action="store_true",
        help="Allow running on a dirty git working tree",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=_REPO_ROOT / "data" / "real_contracts",
        help="Path to real_contracts directory",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=_REPO_ROOT / "eval" / "results",
        help="Directory for JSON and review CSV outputs",
    )
    parser.add_argument(
        "--timeout-seconds",
        type=float,
        default=120.0,
        help="Per-contract processing timeout in seconds",
    )
    parser.add_argument(
        "--provider",
        type=str,
        default=None,
        help="Optional LLM provider override (e.g. fake)",
    )
    parser.add_argument(
        "--delay-seconds",
        type=float,
        default=4.0,
        help="Pause before each question, to stay inside the provider's free limits",
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Ignore saved progress and start again",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    args = build_arg_parser().parse_args(argv)
    res = run_eval(
        split=args.split,
        allow_dirty=args.allow_dirty,
        data_dir=args.data_dir,
        output_dir=args.output_dir,
        contract_timeout_seconds=args.timeout_seconds,
        provider_override=args.provider,
        delay_seconds=args.delay_seconds,
        resume=not args.no_resume,
    )
    print(format_summary_table(res["payload"]["summary"]))
    payload = res["payload"]
    not_run = ", ".join(c["id"] for c in payload["contracts_not_run"]) or "none"
    print(f"\nNot run (no PDF):          {not_run}")
    print(f"Parsed, no questions:      {', '.join(payload['contracts_without_questions']) or 'none'}")
    print(f"JSON written to:            {res['json_path']}")
    print(f"Answers review CSV written: {res['answers_csv_path']}")
    print(f"Findings review CSV written:{res['findings_csv_path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
