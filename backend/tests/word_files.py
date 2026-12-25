"""Builds small Word files for tests, without a Word library."""

from __future__ import annotations

import io
import zipfile

_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml"
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG = "http://schemas.openxmlformats.org/package/2006"


def run(text: str, props: str = "", tag: str = "t") -> str:
    return f'<w:r><w:rPr>{props}</w:rPr><w:{tag} xml:space="preserve">{text}</w:{tag}></w:r>'


def para(*content: str, style: str = "") -> str:
    props = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    return f"<w:p>{props}{''.join(content)}</w:p>"


def ins(text: str, author: str = "Asha") -> str:
    return f'<w:ins w:id="1" w:author="{author}" w:date="2026-01-01T00:00:00Z">{run(text)}</w:ins>'


def deleted(text: str, author: str = "Ben") -> str:
    return f'<w:del w:id="2" w:author="{author}" w:date="2026-01-01T00:00:00Z">{run(text, tag="delText")}</w:del>'


CONTRACT = "".join(
    para(run(t))
    for t in (
        "SERVICES AGREEMENT",
        "1. Services. The Supplier shall provide the services described in Schedule A.",
        "2. Fees. The Client shall pay the Supplier a fee of Rs. 5,00,000 (Rupees Five Lakh only).",
        "3. Term. This Agreement starts on 1 January 2026 and ends on 31 December 2026.",
        "4. Termination. Either party may terminate this Agreement on thirty (30) days written notice.",
        "5. Governing Law. This Agreement is governed by the laws of India.",
    )
)


def docx(body: str = CONTRACT, extra: dict[str, str] | None = None, content_type: str = f"{_CT}.document.main+xml") -> bytes:
    files = {
        "[Content_Types].xml": (
            f'<Types xmlns="{_PKG}/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            f'<Override PartName="/word/document.xml" ContentType="{content_type}"/>'
            f'<Override PartName="/word/styles.xml" ContentType="{_CT}.styles+xml"/></Types>'
        ),
        "_rels/.rels": (
            f'<Relationships xmlns="{_PKG}/relationships">'
            f'<Relationship Id="rId1" Type="{_REL}/officeDocument" Target="word/document.xml"/></Relationships>'
        ),
        "word/_rels/document.xml.rels": (
            f'<Relationships xmlns="{_PKG}/relationships">'
            f'<Relationship Id="rId1" Type="{_REL}/styles" Target="styles.xml"/></Relationships>'
        ),
        "word/styles.xml": f"<w:styles {_NS}/>",
        "word/document.xml": f"<w:document {_NS}><w:body>{body}</w:body></w:document>",
        **(extra or {}),
    }
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in files.items():
            z.writestr(zipfile.ZipInfo(name), text)  # fixed date: same content, same bytes
    return out.getvalue()


def xml_part(tag: str, content: str) -> str:
    return f"<w:{tag} {_NS}>{content}</w:{tag}>"
