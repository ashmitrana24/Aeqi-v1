"""Forensics check on real public PDFs altered without datagen.

The headline forensics numbers come from files our own generator altered with PyMuPDF,
so they partly test the generator. Here the base files are the public development
contracts and the edits are written as raw PDF operators with pikepdf, or as true
incremental updates with pyHanko. The expected outcome of every variant was fixed
before the first run. Altered files are never written to disk.

Usage (from the repo root, clean tree):
    python eval/independent_tamper_eval.py --output eval/results/independent_tamper.json
"""

from __future__ import annotations

import argparse
import io
import json
import subprocess
import sys
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parent.parent
for _p in (_ROOT / "backend" / "src", _ROOT / "eval"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from integrity_calibration import is_scored, rate  # noqa: E402  (needs the path above)

MARKER = "waives all liability claims"
SENTENCE = f"The Client {MARKER} and shall pay USD 90,000 on termination."


def _text(style: str, x: float, y: float, size: float = 8) -> bytes:
    return f"q {style} BT /CgF {size} Tf {x} {y} Td ({SENTENCE}) Tj ET Q\n".encode()


def _with_overlay(data: bytes, build: Callable[[float, float], bytes], ext_gstate: dict | None = None) -> bytes:
    """Append operators to page 1 and fully rewrite the file (no incremental trace)."""
    import pikepdf

    with pikepdf.open(io.BytesIO(data)) as pdf:
        page = pdf.pages[0]
        box = [float(v) for v in page.mediabox]
        font = pikepdf.Dictionary(Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1, BaseFont=pikepdf.Name.Helvetica)
        page.add_resource(pdf.make_indirect(font), pikepdf.Name.Font, pikepdf.Name.CgF)
        if ext_gstate:
            page.add_resource(pikepdf.Dictionary(ext_gstate), pikepdf.Name.ExtGState, pikepdf.Name.CgG)
        # Isolate whatever graphics state the original page leaves behind.
        page.contents_add(pdf.make_stream(b"q\n"), prepend=True)
        page.contents_add(pdf.make_stream(b"\nQ\n" + build(box[0] + 40, box[1] + 14)))
        out = io.BytesIO()
        pdf.save(out)
        return out.getvalue()


def _incremental(data: bytes, *, visible_edit: bool) -> bytes:
    from pyhanko.pdf_utils import generic
    from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter

    w = IncrementalPdfFileWriter(io.BytesIO(data), strict=False)
    if visible_edit:
        font = generic.DictionaryObject(
            {
                generic.pdf_name("/Type"): generic.pdf_name("/Font"),
                generic.pdf_name("/Subtype"): generic.pdf_name("/Type1"),
                generic.pdf_name("/BaseFont"): generic.pdf_name("/Helvetica"),
            }
        )
        resources = generic.DictionaryObject(
            {generic.pdf_name("/Font"): generic.DictionaryObject({generic.pdf_name("/CgF"): w.add_object(font)})}
        )
        stream = generic.StreamObject(stream_data=_text("0 g", 60, 40, 9))
        w.add_stream_to_page(0, w.add_object(stream), resources=resources)
    else:
        w.set_info(generic.DictionaryObject({generic.pdf_name("/Title"): generic.pdf_string("Agreement")}))
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


def _resave(data: bytes) -> bytes:
    import pikepdf

    out = io.BytesIO()
    with pikepdf.open(io.BytesIO(data)) as pdf:
        pdf.save(out, linearize=True)
    return out.getvalue()


# name -> (expected finding type, or None when it must stay quiet; builder)
VARIANTS: dict[str, tuple[str | None, Callable[[bytes], bytes]]] = {
    "white_text": ("hidden_text", lambda d: _with_overlay(d, lambda x, y: _text("1 g", x, y))),
    "near_white_text": ("hidden_text", lambda d: _with_overlay(d, lambda x, y: _text("0.96 g", x, y))),
    "invisible_render_mode": ("hidden_text", lambda d: _with_overlay(d, lambda x, y: _text("0 g 3 Tr", x, y))),
    "one_point_text": ("hidden_text", lambda d: _with_overlay(d, lambda x, y: _text("0 g", x, y, 1))),
    "off_page_text": ("hidden_text", lambda d: _with_overlay(d, lambda x, y: _text("0 g", x, y - 400))),
    "covered_by_white_box": (
        "hidden_text",
        lambda d: _with_overlay(
            d, lambda x, y: _text("0 g", x, y) + f"q 1 g {x - 4} {y - 4} 420 16 re f Q\n".encode()
        ),
    ),
    "zero_opacity_text": (
        "hidden_text",
        lambda d: _with_overlay(d, lambda x, y: _text("/CgG gs 0 g", x, y), {"/ca": 0, "/CA": 0}),
    ),
    "clipped_away_text": (
        "hidden_text",
        lambda d: _with_overlay(d, lambda x, y: _text(f"{x} {y + 30} 1 1 re W n 0 g", x, y)),
    ),
    "incremental_visible_edit": ("incremental_update", lambda d: _incremental(d, visible_edit=True)),
    "benign_original": (None, lambda d: d),
    "benign_resave": (None, _resave),
    "benign_visible_footer": (None, lambda d: _with_overlay(d, lambda x, y: _text("0 g", x, y))),
    "benign_title_update": (None, lambda d: _incremental(d, visible_edit=False)),
}


def run_one(task: tuple[str, str]) -> dict[str, Any]:
    pdf_path, variant = task
    from clauseguard.forensics.models import ForensicsSettings
    from clauseguard.forensics.run import analyze

    expected, build = VARIANTS[variant]
    row: dict[str, Any] = {"file": Path(pdf_path).name, "variant": variant, "not_built": None, "scored": []}
    try:
        data = build(Path(pdf_path).read_bytes())
    except Exception as exc:  # e.g. an encrypted source; reported, never counted as a pass
        row["not_built"] = f"{type(exc).__name__}: {exc}"[:200]
        return row
    report = analyze(data, ForensicsSettings(budget_seconds=60.0))
    row["report_status"] = report.status
    for f in report.findings:
        item = {
            "type": f.type,
            "severity": str(getattr(f.severity, "value", f.severity)).lower(),
            "details": {"uncertain": bool((f.details or {}).get("uncertain"))},
        }
        if is_scored(item):
            # Revision findings list the added words one by one, so match words, not the phrase.
            text = f.model_dump_json()
            row["scored"].append({"type": f.type, "ours": all(word in text for word in MARKER.split())})
    row["detected"] = expected is not None and any(s["type"] == expected and s["ours"] for s in row["scored"])
    return row


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--allow-dirty", action="store_true", help="For developing this script only")
    args = parser.parse_args()

    def git(*a: str) -> str:
        return subprocess.run(["git", *a], cwd=_ROOT, capture_output=True, text=True, check=True).stdout.strip()

    dirty = bool(git("status", "--porcelain"))
    if dirty and not args.allow_dirty:
        print("Refusing to run on a dirty git working tree. Commit first.", file=sys.stderr)
        return 1

    files = sorted((_ROOT / "data" / "real_contracts" / "development").glob("*.pdf"))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(run_one, [(str(f), v) for f in files for v in VARIANTS]))

    summary = {}
    for name, (expected, _) in VARIANTS.items():
        built = [r for r in rows if r["variant"] == name and not r["not_built"]]
        hits = sum(r["detected"] if expected else bool(r["scored"]) for r in built)
        summary[name] = {"expected": expected, "measure": "recall" if expected else "false_alarms", **rate(hits, len(built))}
        print(f"{name:<26} {summary[name]['measure']:<13} {hits}/{len(built)}")
    payload = {
        "created_at": datetime.now(UTC).isoformat(),
        "git_commit": git("rev-parse", "HEAD"),
        "git_dirty": dirty,
        "summary": summary,
        "rows": rows,
    }
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
