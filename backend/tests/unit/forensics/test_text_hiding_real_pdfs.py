"""Hiding methods found by eval/independent_tamper_eval.py on real PDFs."""

from __future__ import annotations

import io

import pikepdf
import pymupdf
import pytest

from clauseguard.forensics.models import ForensicsSettings
from clauseguard.forensics.text_hiding import detect_text_hiding

SECRET = "The Client waives all liability claims."


def _pdf(ops: str = "", image: tuple[pymupdf.Rect, tuple[int, int, int], int] | None = None) -> bytes:
    """One page with visible body text, an optional flat-colour image, then raw operators on top."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 300), "1. Payment. The Client shall pay within thirty days.")
    if image:
        rect, rgb, px = image
        pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, px, px))
        pix.set_rect(pix.irect, rgb)
        page.insert_image(rect, pixmap=pix, keep_proportion=False)
    with pikepdf.open(io.BytesIO(doc.tobytes())) as pdf:
        font = pikepdf.Dictionary(Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1, BaseFont=pikepdf.Name.Helvetica)
        pdf.pages[0].add_resource(pdf.make_indirect(font), pikepdf.Name.Font, pikepdf.Name.F9)
        pdf.pages[0].contents_add(pdf.make_stream(b"q\n"), prepend=True)
        pdf.pages[0].contents_add(pdf.make_stream(f"\nQ\n{ops}".encode()))
        out = io.BytesIO()
        pdf.save(out)
    return out.getvalue()


def _text(style: str, y: int = 40) -> str:
    return f"q {style} BT /F9 9 Tf 72 {y} Td ({SECRET}) Tj ET Q"


def _found(data: bytes) -> list[str]:
    return [f.details.get("subtype", "") for f in detect_text_hiding(data, ForensicsSettings()) if "waives" in f.evidence]


LOGO = (pymupdf.Rect(72, 40, 132, 80), (20, 40, 120), 400)
FULL_PAGE = (pymupdf.Rect(0, 0, 595, 842), (255, 255, 255), 400)


@pytest.mark.unit
def test_text_clipped_away_is_hidden() -> None:
    assert _found(_pdf(_text("300 700 1 1 re W n"))) == ["clipped_text"]


@pytest.mark.unit
def test_text_inside_its_clip_is_not_flagged() -> None:
    assert _found(_pdf(_text("60 30 400 30 re W n"))) == []


@pytest.mark.unit
def test_partly_clipped_text_is_not_flagged() -> None:
    # Table cells routinely cut off the end of a long line.
    assert _found(_pdf(_text("60 30 120 30 re W n"))) == []


@pytest.mark.unit
def test_logo_does_not_excuse_invisible_text_elsewhere() -> None:
    assert len(_found(_pdf(_text("3 Tr"), image=LOGO))) == 1


@pytest.mark.unit
def test_ocr_layer_over_a_scan_is_not_flagged() -> None:
    assert _found(_pdf(_text("3 Tr"), image=FULL_PAGE)) == []


@pytest.mark.unit
def test_clipped_text_over_a_scan_is_still_hidden() -> None:
    # OCR layers use invisible render mode; normal text clipped away does not belong to one.
    assert _found(_pdf(_text("300 700 1 1 re W n"), image=FULL_PAGE)) == ["clipped_text"]


@pytest.mark.unit
def test_clipped_ocr_layer_over_a_scan_is_not_flagged() -> None:
    assert _found(_pdf(_text("300 700 1 1 re W n 3 Tr"), image=FULL_PAGE)) == []


@pytest.mark.unit
def test_white_title_on_a_dark_image_is_not_flagged() -> None:
    banner = (pymupdf.Rect(0, 780, 595, 842), (20, 40, 120), 50)
    assert _found(_pdf(_text("1 g"), image=banner)) == []


@pytest.mark.unit
def test_white_text_on_a_white_image_is_still_flagged() -> None:
    banner = (pymupdf.Rect(0, 780, 595, 842), (255, 255, 255), 50)
    assert len(_found(_pdf(_text("1 g"), image=banner))) == 1


# One text object draws the page header, then the page number near the bottom. PyMuPDF
# reports both as a single span whose bbox is most of the page.
_HEADER_AND_FOOTER = "q 0 g BT /F9 9 Tf 72 790 Td (Tender Document No. 12) Tj 0 -760 Td (Page 56) Tj ET Q\n"


def _white(x: float, y: float, w: float, h: float) -> str:
    return f"q 1 g {x} {y} {w} {h} re f Q\n"


def _covered(ops: str) -> list:
    findings = detect_text_hiding(_pdf(ops), ForensicsSettings())
    return [f for f in findings if f.details.get("subtype") == "occluded_text"]


def test_white_cell_between_header_and_page_number_is_not_a_cover():
    """False alarm on a public model tender: white table cells sat between header and page number."""
    assert _covered(_HEADER_AND_FOOTER + _white(76, 600, 440, 14)) == []


@pytest.mark.parametrize(("y", "top"), [(787, 40), (27, 800)], ids=["header", "page_number"])
def test_covering_either_part_of_a_merged_span_is_still_found(y: int, top: int):
    (finding,) = _covered(_HEADER_AND_FOOTER + _white(70, y, 200, 12))
    assert finding.bbox[3] - finding.bbox[1] < 20, "the highlight marks the covered line, not the page"
    assert abs(finding.bbox[1] - top) < 20


def test_covering_one_amount_inside_a_line_is_found():
    line = "q 0 g BT /F9 9 Tf 72 500 Td (Fee: USD 90,000 per year) Tj ET Q\n"
    (finding,) = _covered(line + _white(113, 497, 30, 11))
    assert finding.details["text"] == "90,000", "only the covered words are quoted, not the whole line"


def test_covering_only_a_full_stop_is_not_hidden_text():
    line = "q 0 g BT /F9 9 Tf 72 500 Td (Payable in 30 days.) Tj ET Q\n"
    width = pymupdf.get_text_length("Payable in 30 days", fontname="helv", fontsize=9)
    assert _covered(line + _white(72 + width, 497, 10, 11)) == []


def test_text_covered_by_two_strips_is_found():
    line = f"q 0 g BT /F9 9 Tf 72 500 Td ({SECRET}) Tj ET Q\n"
    assert _covered(line + _white(70, 497, 90, 11) + _white(160, 497, 120, 11))
