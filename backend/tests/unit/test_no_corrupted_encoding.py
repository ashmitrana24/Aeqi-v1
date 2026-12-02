"""Ensure no double-encoded UTF-8 / mojibake sequences exist in backend/src."""

from pathlib import Path

CORRUPTED_SEQUENCES = (
    "\u00e2\u201a",  # mojibake prefix for rupee/euro/etc.
    "\u00c2\u00a3",  # mojibake for pound sign
    "\u00e2\u20ac",  # mojibake prefix for smart quotes/dashes
    "\u00c3",        # mojibake Latin-1 A-tilde
    "\u00c2",        # mojibake Latin-1 A-circumflex
)


def test_no_corrupted_encoding_in_backend_src() -> None:
    src_root = Path(__file__).resolve().parents[2] / "src"
    assert src_root.is_dir()

    hits: list[str] = []
    for path in sorted(src_root.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), 1):
            for seq in CORRUPTED_SEQUENCES:
                if seq in line:
                    hits.append(f"{path.relative_to(src_root)}:{lineno}: {seq!r}")
    assert not hits, f"Found corrupted encoding sequences in backend/src:\n" + "\n".join(hits)
