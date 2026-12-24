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
