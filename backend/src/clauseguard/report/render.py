"""Turn the report HTML into a PDF: page layout, contents page numbers, header, footer, watermark."""

from __future__ import annotations

import io
import re
import threading
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pymupdf

LOGO_PATH = Path(__file__).with_name("aeqi-logo.svg")
PAGE = pymupdf.paper_rect("a4")
BODY = pymupdf.Rect(48, 66, PAGE.width - 48, PAGE.height - 58)
MUTED = (0.435, 0.408, 0.384)
RULE = (0.906, 0.898, 0.894)
# Drawn under the text, so it must be pale enough to read over.
WATERMARK_COLOUR = "#eeecea"
WATERMARK_WIDTH = 400
CELL_PADDING = 7
# A heading needs this much room under it, or it moves to the next page with its text.
ROOM_AFTER_HEADING = 60
MAX_BREAKS = 20
MAX_PAGES = 2000
_HEADING_TAG = re.compile(r"<h[1-6]\b")  # contract text is escaped, so only our own tags match

CSS = """
body { margin: 0; font-family: sans-serif; font-size: 9.5pt; line-height: 1.4; color: #1c1917; }
h1 { font-size: 22pt; margin: 0 0 4pt 0; }
h2 { font-size: 16pt; margin: 22pt 0 6pt 0; }
h3.page { page-break-before: always; margin-top: 0; }
h3 { font-size: 12pt; margin: 14pt 0 4pt 0; }
h4 { font-size: 10pt; margin: 8pt 0 2pt 0; }
p { margin: 0 0 6pt 0; }
ul { margin: 0 0 6pt 0; padding-left: 16pt; }
table { width: 100%; border-collapse: collapse; margin: 4pt 0 10pt 0; }
th { text-align: left; font-size: 8pt; color: #57534d; border-bottom: 1pt solid #1c1917; padding: 3pt 7pt 3pt 0; }
td { border-bottom: 0.5pt solid #d6d3d1; padding: 4pt 7pt 4pt 0; vertical-align: top; }
.small { font-size: 8pt; color: #57534d; }
.mono { font-family: monospace; font-size: 8pt; }
.quote { border-left: 2pt solid #1252a1; padding: 2pt 0 2pt 8pt; margin: 3pt 0 6pt 0; color: #44403b; }
.critical { color: #b91c1c; font-weight: bold; }
.high { color: #c2410c; font-weight: bold; }
.medium { color: #b45309; font-weight: bold; }
.low { color: #44403b; font-weight: bold; }
.good { color: #065f46; font-weight: bold; }
.score { font-size: 24pt; font-weight: bold; }
"""

# PyMuPDF is not thread-safe, and API requests run on a thread pool.
_render_lock = threading.Lock()


@lru_cache(maxsize=2)
def _logo_pdf(colour: str) -> bytes:
    svg = LOGO_PATH.read_text(encoding="utf-8").replace("#0A0A0A", colour)
    with pymupdf.open(stream=svg.encode(), filetype="svg") as doc:
        return doc.convert_to_pdf()


@dataclass(frozen=True)
class _Heading:
    level: int
    id: str
    title: str
    page: int
    top: float
    bottom: float


def _layout(html: str) -> tuple[bytes, list[_Heading]]:
    """Flow the HTML over pages. Returns the PDF and where each heading landed."""
    headings: list[_Heading] = []
    page_no = 0

    def record(position: pymupdf.Story) -> None:
        if position.open_close & 1 and position.heading:
            _, top, _, bottom = position.rect
            headings.append(_Heading(position.heading, position.id or "", (position.text or "").strip(), page_no, top, bottom))

    # No archive is given, so nothing in the HTML can load a file or a web address.
    story = pymupdf.Story(html=html, user_css=CSS)
    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    more = 1
    while more:
        page_no += 1
        if page_no > MAX_PAGES:
            raise RuntimeError("The report did not finish within the page limit")
        device = writer.begin_page(PAGE)
        more, _ = story.place(BODY)
        story.element_positions(record)
        story.draw(device)
        writer.end_page()
    writer.close()
    return buffer.getvalue(), headings


def _keep_headings_with_text(html: str) -> str:
    """Start a new page before any heading that would sit alone at the bottom of one.

    Each break moves everything after it, so headings are fixed one at a time from the top.
    This is only about looks, so it stops after a fixed number of rounds.
    """
    for _ in range(MAX_BREAKS):
        _, headings = _layout(html)
        tags = list(_HEADING_TAG.finditer(html))
        if len(tags) != len(headings):
            break
        last_page = headings[-1].page if headings else 0
        stranded = next((
            i for i, h in enumerate(headings)
            if h.bottom > BODY.y1 - ROOM_AFTER_HEADING and h.top > BODY.y0 + 200 and h.page < last_page
        ), None)
        if stranded is None:
            break
        end = tags[stranded].end()
        html = f'{html[:end]} style="page-break-before: always; margin-top: 0"{html[end:]}'
    return html


def _decorate(doc: pymupdf.Document, filename: str, report_id: str) -> None:
    with (
        pymupdf.open(stream=_logo_pdf(WATERMARK_COLOUR), filetype="pdf") as mark,
        pymupdf.open(stream=_logo_pdf("#1c1917"), filetype="pdf") as logo,
    ):
        ratio = mark[0].rect.height / mark[0].rect.width
        half_w, half_h = WATERMARK_WIDTH / 2, WATERMARK_WIDTH * ratio / 2
        centre = pymupdf.Point(PAGE.width / 2, PAGE.height / 2)
        mark_box = pymupdf.Rect(centre.x - half_w, centre.y - half_h, centre.x + half_w, centre.y + half_h)
        for page in doc:
            page.show_pdf_page(mark_box, mark, 0, overlay=False)
            page.show_pdf_page(pymupdf.Rect(42, 20, 42 + 26 / ratio, 46), logo, 0)
            name = filename if len(filename) <= 70 else filename[:67] + "..."
            page.insert_htmlbox(
                pymupdf.Rect(170, 27, BODY.x1, 44),
                f'<p style="text-align:right;font-family:sans-serif;font-size:8pt;color:#6f6862">{_escape(name)}</p>',
            )
            page.draw_line((BODY.x0, 50), (BODY.x1, 50), color=RULE, width=0.7)
            page.draw_line((BODY.x0, PAGE.height - 44), (BODY.x1, PAGE.height - 44), color=RULE, width=0.7)
            y = PAGE.height - 30
            page.insert_text((BODY.x0, y), f"Automated review, not legal advice.  Report {report_id}", fontsize=7.5, color=MUTED)
            label = f"Page {page.number + 1} of {doc.page_count}"
            page.insert_text((BODY.x1 - pymupdf.get_text_length(label, fontsize=7.5), y), label, fontsize=7.5, color=MUTED)


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render_pdf(html: str, *, title: str, filename: str, report_id: str) -> bytes:
    """Build the PDF. ``{{page:ID}}`` in the HTML becomes the page number of heading ID."""
    with _render_lock:
        html = _keep_headings_with_text(html)
        for heading in _layout(html)[1]:
            html = html.replace("{{page:" + heading.id + "}}", str(heading.page))
        pdf, headings = _layout(html)
        with pymupdf.open(stream=pdf, filetype="pdf") as doc:
            _decorate(doc, filename, report_id)
            doc.set_toc([[h.level - 1, h.title, h.page] for h in headings if h.level in (2, 3) and h.id])
            doc.set_metadata({"title": title, "author": "Aeqi", "creator": "Aeqi", "producer": "Aeqi"})
            return doc.tobytes(garbage=3, deflate=True, use_objstms=1)
