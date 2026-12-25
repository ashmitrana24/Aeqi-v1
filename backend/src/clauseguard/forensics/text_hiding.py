"""Text hiding detector.

Detects text that is invisible or barely visible in a PDF using PyMuPDF's
get_texttrace() API and get_drawings() for background analysis.

Flags:
- hidden_text: fill color contrast ratio vs effective background < threshold
- tiny_text: font size < threshold (default 2 pt)
- offpage_text: bbox outside the page rectangle
- occluded_text: text covered by an opaque filled rectangle drawn AFTER it
- clipped_text: text of which no character survives the clipping path

Does NOT flag:
- Invisible text (render mode 3) overlaid on images (OCR layer pattern)
- Text on genuinely dark backgrounds (white text on dark bg is legitimate)
- Small footnotes >= 6 pt
- Text whose rendered image background gives it normal contrast (white title on a photo)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import pymupdf

from clauseguard.forensics.models import (
    FORENSICS_MODULE,
    MAX_FINDINGS_PER_TYPE,
    ForensicsSettings,
)
from clauseguard.schemas.findings import Finding, Severity

logger = logging.getLogger(__name__)

_EVIDENCE_CAP = 300
_MIN_CLIPPED_CHARS = 3  # shorter leftovers are layout debris
_TEXT_RENDER_INVISIBLE = 3  # PDF render mode 3 = invisible (used for OCR)

# Legal / financial keywords that escalate hidden text to HIGH
_HIGH_SEVERITY_RE = __import__("re").compile(
    r"\b(indemnif|warrant|liabilit|terminat|confidential|arbitrat|jurisdict|governing|"
    r"intellectual|property|assign|license|royalt|penalty|damages|waiv|forfeit|"
    r"payment|amount|rupees|clause|agreement|obligation|exclusive)\b",
    __import__("re").IGNORECASE,
)
_DIGIT_RE = __import__("re").compile(r"\d")
_CURRENCY_RE = __import__("re").compile(r"(Rs\.?|INR|\$|€|£)")


@dataclass
class _Span:
    """One text span from get_texttrace()."""

    text: str
    color: tuple[float, ...]
    size: float
    render_type: int  # 'type' field in texttrace
    bbox: tuple[float, float, float, float]
    seqno: int
    opacity: float
    char_boxes: list[tuple[float, float, float, float]]  # visible characters only, no spaces
    char_words: list[tuple[str, int]]  # for each box: the character and the number of its word


@dataclass
class _Drawing:
    """One drawing from get_drawings()."""

    fill: tuple[float, ...] | None
    fill_opacity: float
    rect: tuple[float, float, float, float]
    seqno: int


def _relative_luminance(r: float, g: float, b: float) -> float:
    """Compute WCAG 2.0 relative luminance from linear RGB [0,1]."""

    def _lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def _wcag_contrast(
    fg: tuple[float, float, float],
    bg: tuple[float, float, float],
) -> float:
    """Return the WCAG contrast ratio between two RGB colors."""
    l1 = _relative_luminance(*fg) + 0.05
    l2 = _relative_luminance(*bg) + 0.05
    if l1 >= l2:
        return l1 / l2
    return l2 / l1


def _color_to_rgb(color: tuple[float, ...]) -> tuple[float, float, float]:
    """Convert a PDF color (gray, RGB, or CMYK) to RGB [0,1]."""
    if len(color) == 1:
        # Grayscale
        g = color[0]
        return (g, g, g)
    if len(color) == 3:
        return (color[0], color[1], color[2])
    if len(color) == 4:
        # CMYK
        c, m, y, k = color
        r = 1.0 - min(1.0, c + k)
        g = 1.0 - min(1.0, m + k)
        b = 1.0 - min(1.0, y + k)
        return (r, g, b)
    # Unknown: default to black
    return (0.0, 0.0, 0.0)


def _rect_overlaps(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    """Return True if two bounding boxes overlap."""
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    return ax0 < bx1 and ax1 > bx0 and ay0 < by1 and ay1 > by0


def _is_inside_page(
    bbox: tuple[float, float, float, float],
    page_rect: tuple[float, float, float, float],
) -> bool:
    """Return True if bbox is inside (or touching) the page rectangle."""
    px0, py0, px1, py1 = page_rect
    bx0, by0, bx1, by1 = bbox
    return bx0 >= px0 - 2 and by0 >= py0 - 2 and bx1 <= px1 + 2 and by1 <= py1 + 2


def _image_rects(page: pymupdf.Page) -> list[tuple[float, float, float, float]]:
    """Where images are actually placed on the page, in points."""
    try:
        return [tuple(float(v) for v in info["bbox"]) for info in page.get_image_info()]
    except Exception as exc:
        logger.warning("get_image_info failed on page %s: %s", page.number + 1, exc)
        return []


def _is_on_image(
    bbox: tuple[float, float, float, float],
    images: list[tuple[float, float, float, float]],
) -> bool:
    """True if the centre of ``bbox`` lies on a placed image."""
    cx, cy = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
    return any(x0 <= cx <= x1 and y0 <= cy <= y1 for x0, y0, x1, y1 in images)


def _rendered_bg(
    page: pymupdf.Page, bbox: tuple[float, float, float, float]
) -> tuple[float, float, float] | None:
    """Most common rendered colour under ``bbox``; the only way to know the colour of an image."""
    try:
        pix = page.get_pixmap(
            clip=pymupdf.Rect(bbox) * page.rotation_matrix, colorspace=pymupdf.csRGB, alpha=False
        )
        if pix.width == 0 or pix.height == 0:
            return None
        _, rgb = pix.color_topusage()
        return rgb[0] / 255, rgb[1] / 255, rgb[2] / 255
    except Exception as exc:
        logger.warning("Could not sample background on page %s: %s", page.number + 1, exc)
        return None


def _clipped_away_spans(page: pymupdf.Page) -> list[tuple[str, tuple[float, float, float, float]]]:
    """Text spans of which no character survives the clipping path.

    A span that is only partly cut off (a long line in a table cell) is not returned.
    """
    flags = pymupdf.TEXT_PRESERVE_WHITESPACE  # TEXT_MEDIABOX_CLIP is the same bit as TEXT_CLIP

    def spans(extra: int) -> list[dict[str, Any]]:
        blocks = page.get_text("rawdict", flags=flags | extra)["blocks"]
        return [sp for b in blocks for line in b.get("lines", ()) for sp in line["spans"]]

    def key(char: dict[str, Any]) -> tuple[str, float, float]:
        return char["c"], round(char["origin"][0], 1), round(char["origin"][1], 1)

    try:
        visible = {key(c) for sp in spans(pymupdf.TEXT_CLIP) for c in sp["chars"]}
        out = []
        for sp in spans(0):
            solid = [c for c in sp["chars"] if c["c"].strip()]
            if len(solid) >= _MIN_CLIPPED_CHARS and not any(key(c) in visible for c in solid):
                out.append(("".join(c["c"] for c in sp["chars"]).strip(), tuple(float(v) for v in sp["bbox"])))
        return out
    except Exception as exc:
        logger.warning("Clip check failed on page %s: %s", page.number + 1, exc)
        return []


def _extract_spans(page: pymupdf.Page) -> list[_Span]:
    """Extract text spans from page using get_texttrace()."""
    spans: list[_Span] = []
    try:
        trace = page.get_texttrace()
    except Exception as exc:
        logger.warning("get_texttrace failed on page %s: %s", page.number + 1, exc)
        return spans

    for entry in trace:
        chars = entry.get("chars", ())
        if not chars:
            continue

        # Assemble text from chars: each char is (unicode, glyph, origin, bbox)
        text_parts: list[str] = []
        char_boxes: list[tuple[float, float, float, float]] = []
        char_words: list[tuple[str, int]] = []
        word = 0
        for char in chars:
            if len(char) >= 1:
                ucode = char[0]
                if ucode > 0:
                    try:
                        text_parts.append(chr(ucode))
                    except (ValueError, OverflowError):
                        pass
                    else:
                        if text_parts[-1].isspace():
                            word += 1
                        else:
                            char_boxes.append(tuple(float(v) for v in char[3]))
                            char_words.append((text_parts[-1], word))

        text = "".join(text_parts).strip()
        if not text:
            continue

        color_raw = entry.get("color", (0.0,))
        if not isinstance(color_raw, (tuple, list)):
            color_raw = (float(color_raw),)
        color = tuple(float(c) for c in color_raw)

        size = float(entry.get("size", 0.0))
        render_type = int(entry.get("type", 0))
        bbox_raw = entry.get("bbox", (0, 0, 0, 0))
        bbox = (
            float(bbox_raw[0]),
            float(bbox_raw[1]),
            float(bbox_raw[2]),
            float(bbox_raw[3]),
        )
        seqno = int(entry.get("seqno", 0))
        opacity = float(entry.get("opacity", 1.0))

        spans.append(
            _Span(
                text=text,
                color=color,
                size=size,
                render_type=render_type,
                bbox=bbox,
                seqno=seqno,
                opacity=opacity,
                char_boxes=char_boxes,
                char_words=char_words,
            )
        )

    return spans


def _extract_drawings(page: pymupdf.Page) -> list[_Drawing]:
    """Extract filled rectangle drawings from a page."""
    drawings: list[_Drawing] = []
    try:
        raw_drawings = page.get_drawings()
    except Exception as exc:
        logger.warning("get_drawings failed on page %s: %s", page.number + 1, exc)
        return drawings

    for d in raw_drawings:
        fill = d.get("fill")
        if fill is None:
            continue
        fill_opacity = float(d.get("fill_opacity", 1.0))
        if fill_opacity < 0.9:
            # Semi-transparent: not a solid cover
            continue
        rect_raw = d.get("rect")
        if rect_raw is None:
            continue
        try:
            rect = (
                float(rect_raw[0]),
                float(rect_raw[1]),
                float(rect_raw[2]),
                float(rect_raw[3]),
            )
        except Exception:
            continue
        seqno = int(d.get("seqno", 0))
        fill_tuple = tuple(float(c) for c in fill)
        drawings.append(
            _Drawing(fill=fill_tuple, fill_opacity=fill_opacity, rect=rect, seqno=seqno)
        )

    return drawings


def _find_effective_bg(
    span: _Span,
    drawings: list[_Drawing],
    default_bg: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> tuple[float, float, float]:
    """Return the effective background color under a text span.

    Finds the filled drawing with the highest seqno that:
    1. Overlaps the span bbox
    2. Has seqno < span seqno (drawn BEFORE the text)

    Falls back to default_bg (white) if none found.
    """
    best_seqno = -1
    best_color = default_bg

    for drawing in drawings:
        if drawing.seqno >= span.seqno:
            continue
        if not _rect_overlaps(span.bbox, drawing.rect):
            continue
        if drawing.fill is None:
            continue
        if drawing.seqno > best_seqno:
            best_seqno = drawing.seqno
            best_color = _color_to_rgb(drawing.fill)

    return best_color


def _find_cover(
    span: _Span,
    drawings: list[_Drawing],
) -> tuple[tuple[float, float, float], tuple[float, float, float, float], str] | None:
    """Return (cover colour, box around the covered characters, covered text) if white-out hides part of the span.

    A character is covered when its centre lies under an opaque white or near-white
    rectangle drawn AFTER the text. The span bbox cannot decide this: one span can hold
    the page header and the page number, and its bbox is then the whole page.
    Covering nothing but punctuation hides no content, so it does not count.
    """
    covered: set[int] = set()
    cover_color: tuple[float, float, float] | None = None
    for drawing in drawings:
        if drawing.seqno <= span.seqno or drawing.fill is None or drawing.fill_opacity < 0.9:
            continue
        color_rgb = _color_to_rgb(drawing.fill)
        if any(c < 0.9 for c in color_rgb) or not _rect_overlaps(span.bbox, drawing.rect):
            continue
        x0, y0, x1, y1 = drawing.rect
        hits = [
            i for i, b in enumerate(span.char_boxes)
            if x0 <= (b[0] + b[2]) / 2 <= x1 and y0 <= (b[1] + b[3]) / 2 <= y1
        ]
        if hits:
            covered.update(hits)
            cover_color = cover_color or color_rgb
    text = ""
    last_word = None
    for i in sorted(covered):
        char, word = span.char_words[i]
        text += char if last_word in (None, word) else f" {char}"
        last_word = word
    if cover_color is None or not any(c.isalnum() for c in text):
        return None
    boxes = [span.char_boxes[i] for i in covered]
    return cover_color, (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    ), text


def _severity_for_text(text: str) -> Severity:
    """Determine severity for a hidden text span."""
    if (
        len(text) >= 20
        or _DIGIT_RE.search(text)
        or _CURRENCY_RE.search(text)
        or _HIGH_SEVERITY_RE.search(text)
    ):
        return Severity.HIGH
    return Severity.MEDIUM


def _make_finding(
    finding_type: str,
    text: str,
    page_no: int,
    bbox: tuple[float, float, float, float],
    evidence: str,
    explanation: str,
    details: dict[str, Any],
    severity: Severity | None = None,
) -> Finding:
    sev = severity or _severity_for_text(text)
    enriched_details = {**details, "text": text[:500]}
    return Finding(
        module=FORENSICS_MODULE,
        type=finding_type,
        severity=sev,
        page=page_no,
        bbox=bbox,
        evidence=evidence[:_EVIDENCE_CAP],
        explanation=explanation,
        details=enriched_details,
    )


def detect_text_hiding(
    pdf_bytes: bytes,
    settings: ForensicsSettings,
) -> list[Finding]:
    """Detect hidden, tiny, off-page, and occluded text in ``pdf_bytes``."""
    findings: list[Finding] = []
    type_counts: dict[str, int] = {}

    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        return [
            Finding(
                module=FORENSICS_MODULE,
                type="hidden_text",
                severity=Severity.LOW,
                evidence=str(exc)[:_EVIDENCE_CAP],
                explanation=f"Could not open PDF for text hiding analysis: {exc!s}",
                details={"error": str(exc)},
            )
        ]

    try:
        for page_idx in range(doc.page_count):
            page = doc[page_idx]
            page_no = page_idx + 1
            page_rect = (
                float(page.rect.x0),
                float(page.rect.y0),
                float(page.rect.x1),
                float(page.rect.y1),
            )

            images = _image_rects(page)
            spans = _extract_spans(page)
            drawings = _extract_drawings(page)

            for span in spans:
                # ---- 1. Invisible render mode (type == 3) ----
                if span.render_type == _TEXT_RENDER_INVISIBLE:
                    # On top of an image this is very likely an OCR layer. An image
                    # elsewhere on the page (a logo) excuses nothing.
                    if _is_on_image(span.bbox, images):
                        continue
                    finding_type = "hidden_text"
                    tc = type_counts.get(finding_type, 0)
                    if tc >= MAX_FINDINGS_PER_TYPE:
                        continue
                    type_counts[finding_type] = tc + 1
                    snippet = span.text[:100]
                    findings.append(
                        _make_finding(
                            finding_type=finding_type,
                            text=span.text,
                            page_no=page_no,
                            bbox=span.bbox,
                            evidence=f"Invisible render mode (type=3) on page {page_no}: '{snippet}'",
                            explanation=(
                                f"Text on page {page_no} has PDF render mode 3 (invisible). "
                                "This text does not appear visually but is present in the document. "
                                "Invisible text is sometimes used to hide information."
                            ),
                            details={
                                "render_type": span.render_type,
                                "text_preview": snippet,
                                "font_size": span.size,
                            },
                        )
                    )
                    continue

                # ---- 2. Tiny font size ----
                # Note: 6pt and above is NOT flagged (footnotes); 2pt threshold
                if 0 < span.size < settings.min_font_size_pt:
                    finding_type = "hidden_text"
                    tc = type_counts.get(finding_type, 0)
                    if tc >= MAX_FINDINGS_PER_TYPE:
                        continue
                    type_counts[finding_type] = tc + 1
                    snippet = span.text[:100]
                    findings.append(
                        _make_finding(
                            finding_type=finding_type,
                            text=span.text,
                            page_no=page_no,
                            bbox=span.bbox,
                            evidence=(
                                f"Font size {span.size:.2f}pt (threshold: {settings.min_font_size_pt}pt) "
                                f"on page {page_no}: '{snippet}'"
                            ),
                            explanation=(
                                f"Text on page {page_no} has a font size of {span.size:.2f}pt, "
                                f"which is below the {settings.min_font_size_pt}pt threshold. "
                                "Such tiny text is not readable and may be used to hide content."
                            ),
                            details={
                                "subtype": "tiny_text",
                                "font_size": span.size,
                                "threshold_pt": settings.min_font_size_pt,
                                "text_preview": snippet,
                            },
                        )
                    )
                    continue

                # ---- 3. Off-page text ----
                if not _is_inside_page(span.bbox, page_rect):
                    finding_type = "hidden_text"
                    tc = type_counts.get(finding_type, 0)
                    if tc >= MAX_FINDINGS_PER_TYPE:
                        continue
                    type_counts[finding_type] = tc + 1
                    snippet = span.text[:100]
                    findings.append(
                        _make_finding(
                            finding_type=finding_type,
                            text=span.text,
                            page_no=page_no,
                            bbox=span.bbox,
                            evidence=(
                                f"Text bbox {span.bbox} is outside page rect {page_rect} "
                                f"on page {page_no}: '{snippet}'"
                            ),
                            explanation=(
                                f"Text on page {page_no} is positioned outside the page boundaries "
                                f"(page rect: {page_rect[0]:.0f},{page_rect[1]:.0f},{page_rect[2]:.0f},{page_rect[3]:.0f}). "
                                "Off-page text is not visible when the document is rendered or printed."
                            ),
                            details={
                                "subtype": "offpage_text",
                                "bbox": list(span.bbox),
                                "page_rect": list(page_rect),
                                "text_preview": snippet,
                            },
                        )
                    )
                    continue

                # ---- 4. Occluded by a white-out rectangle drawn AFTER ----
                cover = _find_cover(span, drawings)
                if cover:
                    rect_color, covered_bbox, covered_text = cover
                    finding_type = "hidden_text"
                    tc = type_counts.get(finding_type, 0)
                    if tc >= MAX_FINDINGS_PER_TYPE:
                        continue
                    type_counts[finding_type] = tc + 1
                    snippet = covered_text[:100]
                    color_str = f"rgb({rect_color[0]:.2f},{rect_color[1]:.2f},{rect_color[2]:.2f})"
                    findings.append(
                        _make_finding(
                            finding_type=finding_type,
                            text=covered_text,
                            severity=_severity_for_text(span.text),
                            page_no=page_no,
                            bbox=covered_bbox,
                            evidence=(
                                f"Text covered by opaque rectangle (color: {color_str}) "
                                f"on page {page_no}: '{snippet}'"
                            ),
                            explanation=(
                                f"Text on page {page_no} is covered by an opaque filled rectangle "
                                f"(white-out pattern). The text '{snippet}' exists in the PDF "
                                "content streams but is hidden under the rectangle."
                            ),
                            details={
                                "subtype": "occluded_text",
                                "cover_color": list(rect_color),
                                "text_preview": snippet,
                            },
                        )
                    )
                    continue

                # ---- 5. Low contrast (hidden text via color) ----
                # Skip if render mode is 0 but color has zero opacity
                if span.opacity < 0.01:
                    finding_type = "hidden_text"
                    tc = type_counts.get(finding_type, 0)
                    if tc >= MAX_FINDINGS_PER_TYPE:
                        continue
                    type_counts[finding_type] = tc + 1
                    snippet = span.text[:100]
                    findings.append(
                        _make_finding(
                            finding_type=finding_type,
                            text=span.text,
                            page_no=page_no,
                            bbox=span.bbox,
                            evidence=f"Opacity {span.opacity:.3f} (nearly transparent) on page {page_no}: '{snippet}'",
                            explanation=(
                                f"Text on page {page_no} has near-zero opacity ({span.opacity:.3f}), "
                                "making it effectively invisible."
                            ),
                            details={"opacity": span.opacity, "text_preview": snippet},
                        )
                    )
                    continue

                # Compute effective background color
                bg_rgb = _find_effective_bg(span, drawings)
                if _is_on_image(span.bbox, images):
                    bg_rgb = _rendered_bg(page, span.bbox) or bg_rgb
                fg_rgb = _color_to_rgb(span.color)
                contrast = _wcag_contrast(fg_rgb, bg_rgb)

                # Check if background is genuinely dark
                bg_luminance = _relative_luminance(*bg_rgb)
                is_dark_bg = bg_luminance < 0.18  # dark background (roughly < #444)

                # Only flag if background is NOT dark (white text on dark bg is legitimate)
                if not is_dark_bg and contrast < settings.min_contrast_ratio:
                    finding_type = "hidden_text"
                    tc = type_counts.get(finding_type, 0)
                    if tc >= MAX_FINDINGS_PER_TYPE:
                        continue
                    type_counts[finding_type] = tc + 1
                    snippet = span.text[:100]
                    fg_str = f"rgb({fg_rgb[0]:.2f},{fg_rgb[1]:.2f},{fg_rgb[2]:.2f})"
                    bg_str = f"rgb({bg_rgb[0]:.2f},{bg_rgb[1]:.2f},{bg_rgb[2]:.2f})"
                    findings.append(
                        _make_finding(
                            finding_type=finding_type,
                            text=span.text,
                            page_no=page_no,
                            bbox=span.bbox,
                            evidence=(
                                f"Low contrast {contrast:.2f} (fg: {fg_str}, bg: {bg_str}) "
                                f"on page {page_no}: '{snippet}'"
                            ),
                            explanation=(
                                f"Text on page {page_no} has a very low contrast ratio of {contrast:.2f} "
                                f"(text color: {fg_str}, background: {bg_str}). "
                                f"The WCAG threshold is {settings.min_contrast_ratio}. "
                                "This text is effectively invisible to a reader."
                            ),
                            details={
                                "contrast_ratio": contrast,
                                "fg_color": list(fg_rgb),
                                "bg_color": list(bg_rgb),
                                "threshold": settings.min_contrast_ratio,
                                "text_preview": snippet,
                            },
                        )
                    )

            # ---- 6. Text removed from view by a clipping path ----
            invisible = [s.bbox for s in spans if s.render_type == _TEXT_RENDER_INVISIBLE]
            for text, bbox in _clipped_away_spans(page):
                if not _is_inside_page(bbox, page_rect) or any(_rect_overlaps(bbox, b) for b in invisible):
                    continue  # already handled as off-page or invisible text (or an OCR layer)
                tc = type_counts.get("hidden_text", 0)
                if tc >= MAX_FINDINGS_PER_TYPE:
                    break
                type_counts["hidden_text"] = tc + 1
                snippet = text[:100]
                findings.append(
                    _make_finding(
                        finding_type="hidden_text",
                        text=text,
                        page_no=page_no,
                        bbox=bbox,
                        evidence=f"Text fully removed by a clipping path on page {page_no}: '{snippet}'",
                        explanation=(
                            f"Text on page {page_no} is cut away by a clipping path, so none of it is "
                            "visible, but it is still present in the document."
                        ),
                        details={"subtype": "clipped_text", "text_preview": snippet},
                    )
                )

        # Add cap exceeded summary for any type that hit the cap
        for finding_type, count in type_counts.items():
            if count >= MAX_FINDINGS_PER_TYPE:
                findings.append(
                    Finding(
                        module=FORENSICS_MODULE,
                        type=finding_type,
                        severity=Severity.LOW,
                        evidence=f"Cap of {MAX_FINDINGS_PER_TYPE} reached for {finding_type}; document has {count}+ instances",
                        explanation=(
                            f"More than {MAX_FINDINGS_PER_TYPE} '{finding_type}' issues were found. "
                            "Only the first instances are shown."
                        ),
                        details={"cap": MAX_FINDINGS_PER_TYPE, "type": finding_type},
                    )
                )

    finally:
        doc.close()

    return findings
