"""Client for the isolated Word-to-PDF converter (see converter/ at the repo root)."""

from __future__ import annotations

import httpx

from clauseguard.config import Settings
from clauseguard.parsing.parse_document import ParseError


class ConverterUnavailable(Exception):
    """The converter is down or busy. The job is retried later."""


def docx_to_pdf(docx: bytes, cfg: Settings) -> bytes:
    """Convert a prepared DOCX. ParseError means the file itself cannot be converted."""
    if not cfg.converter_url:
        raise ConverterUnavailable("CONVERTER_URL is not set")
    try:
        resp = httpx.post(
            f"{cfg.converter_url.rstrip('/')}/convert", content=docx, timeout=cfg.converter_timeout_seconds
        )
    except httpx.HTTPError as exc:
        raise ConverterUnavailable(f"Word converter not reachable: {type(exc).__name__}") from exc
    if resp.status_code == 422:
        raise ParseError("This Word file could not be converted. Save it as a PDF and upload that instead.")
    if resp.status_code != 200 or not resp.content.startswith(b"%PDF-"):
        raise ConverterUnavailable(f"Word converter answered {resp.status_code}")
    return resp.content
