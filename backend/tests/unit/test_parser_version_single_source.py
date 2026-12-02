"""Ensure PARSER_VERSION is defined in one canonical module and not hardcoded elsewhere."""

from __future__ import annotations

import re
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
_CANONICAL_REL = Path("backend/src/clauseguard/parsing/__init__.py")
_ASSIGN_RE = re.compile(r'^\s*PARSER_VERSION\s*=\s*["\']', re.MULTILINE)
_CLEAN_SEG_RE = re.compile(r'["\']\d+\.\d+\.\d+_clean_segments["\']')


def test_parser_version_single_source_of_truth() -> None:
    """Fail if any Python file outside parsing/__init__.py hardcodes PARSER_VERSION or a version string."""
    offenders: list[str] = []
    for root_name in ("backend/src", "backend/tests", "eval"):
        root = _REPO_ROOT / root_name
        if not root.exists():
            continue
        for path in sorted(root.rglob("*.py")):
            rel = path.relative_to(_REPO_ROOT)
            if rel == _CANONICAL_REL or path.name == Path(__file__).name or path.name == "test_harness_guard.py":
                continue
            text = path.read_text(encoding="utf-8")
            if _ASSIGN_RE.search(text) or _CLEAN_SEG_RE.search(text):
                offenders.append(str(rel))

    assert not offenders, f"Hardcoded PARSER_VERSION found outside {_CANONICAL_REL}: {offenders}"
