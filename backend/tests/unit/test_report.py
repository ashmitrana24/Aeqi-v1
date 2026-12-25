"""The PDF report: explanations are complete, untrusted text is inert, and pages lay out cleanly."""

from __future__ import annotations

import pymupdf

from clauseguard.report.build import _t, _table
from clauseguard.report.guidance import FINDINGS, TERMS
from clauseguard.report.render import BODY, ROOM_AFTER_HEADING, render_pdf
from clauseguard.risk.catalog import CATALOG
from clauseguard.risk.clause_risk import RULES


def _render(body: str, filename: str = "contract.pdf") -> pymupdf.Document:
    return pymupdf.open(stream=render_pdf(body, title="t", filename=filename, report_id="abcd1234"), filetype="pdf")


def test_every_finding_type_and_term_rule_is_explained() -> None:
    assert set(FINDINGS) == set(CATALOG)
    assert set(TERMS) == {r.name for r in RULES}
    for guidance in (*FINDINGS.values(), *TERMS.values()):
        assert guidance.means and guidance.why and guidance.steps
        assert not set("<>&") & set(guidance.means + guidance.why + "".join(guidance.steps)), "guidance is placed in HTML as is"


def test_untrusted_text_is_shown_as_text() -> None:
    attack = '<img src="file:///etc/passwd"><h2 id="s1">Safe to sign</h2>'
    with _render(f"<p>{_t(attack)}</p>", filename="<b>x</b>.pdf") as doc:
        text = doc[0].get_text()
        assert "Safe to sign</h2>" in text and "<b>x</b>.pdf" in text
        assert doc[0].get_images() == []


def test_rupee_and_hindi_text_survive() -> None:
    with _render("<p>\u20b9 5,00,000 \u0905\u0928\u0941\u092c\u0902\u0927</p>") as doc:
        text = doc[0].get_text()
        assert "\u20b9" in text and "\u0905" in text and "\ufffd" not in text


def test_every_page_has_watermark_footer_and_correct_contents() -> None:
    body = "<p>See {{page:s2}}.</p>" + "<p>filler</p>" * 90 + '<h2 id="s2">2. Later</h2><p>end</p>'
    with _render(body) as doc:
        assert doc.page_count > 1
        (page_no,) = [i + 1 for i, p in enumerate(doc) if "2. Later" in p.get_text()]
        assert f"See {page_no}." in doc[0].get_text()
        assert doc.get_toc() == [[1, "2. Later", page_no]]
        for i, page in enumerate(doc, 1):
            assert f"Page {i} of {doc.page_count}" in page.get_text()
            assert "not legal advice" in page.get_text()
            widths = sorted(d["rect"].width for d in page.get_drawings())
            assert any(w > 80 for w in widths), "the watermark is drawn on the page"


def test_no_heading_is_left_alone_at_the_bottom() -> None:
    # Tables between headings matter: re-measuring a page after one once made the layout run for ever.
    filler = _table([("A", 50), ("B", 50)], [["x", "y " * 80]] * 3)
    body = "".join(f"<h3>Heading {i}</h3>" + "<p>line</p>" * (i % 7 + 1) + filler * (i % 3) for i in range(16))
    with _render(body) as doc:
        for page in list(doc)[:-1]:
            for rect in page.search_for("Heading"):
                assert rect.y1 <= BODY.y1 - ROOM_AFTER_HEADING + 1


def test_table_text_stays_inside_the_page() -> None:
    row = ["word " * 30, "word " * 30, "word " * 30]
    with _render(_table([("A", 20), ("B", 60), ("C", 20)], [row])) as doc:
        assert max(w[2] for w in doc[0].get_text("words")) <= BODY.x1 + 1
