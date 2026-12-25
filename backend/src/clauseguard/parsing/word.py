"""Check an uploaded Word file and prepare it for conversion to PDF.

A Word file can hold text that a reader does not see: tracked deletions and hidden runs.
A converter may print deleted text as if it were part of the contract, or drop hidden text
without a word. So both are taken out here, and reported as findings, before conversion.
The text that goes on to analysis is the document with every tracked change accepted.
"""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass, field

from lxml import etree

from clauseguard.forensics.models import FORENSICS_MODULE
from clauseguard.schemas.findings import Finding, Severity

MAX_ENTRIES = 5_000
MAX_UNPACKED_BYTES = 200 * 1024 * 1024
_OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"  # old .doc files and password-protected .docx files
_MAIN_TYPE = b"wordprocessingml.document.main+xml"
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_ON = {None, "1", "true", "on"}


class WordFileError(Exception):
    """The upload cannot be accepted. ``code`` is for the API, the message is for the user."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass
class PreparedWordFile:
    docx: bytes
    findings: list[Finding] = field(default_factory=list)


def looks_like_word(head: bytes) -> bool:
    """True for zip-based and old binary Office files; check_word_file gives the exact answer."""
    return head.startswith((b"PK\x03\x04", _OLE_MAGIC))


def check_word_file(data: bytes) -> None:
    """Raise WordFileError unless this is a plain, readable .docx of a sane size."""
    if data.startswith(_OLE_MAGIC):
        raise WordFileError(
            "unsupported_word_file",
            "This Word file is password-protected or in the old .doc format. "
            "Remove the password, or save it as .docx, and upload it again.",
        )
    damaged = WordFileError("invalid_docx", "This file could not be opened as a Word document. It may be damaged.")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            infos = z.infolist()
            # Sizes in the directory can lie, but zipfile stops reading at the declared size.
            if len(infos) > MAX_ENTRIES or sum(i.file_size for i in infos) > MAX_UNPACKED_BYTES:
                raise WordFileError("docx_too_large", "This Word file unpacks to an unusually large size.")
            names = {i.filename for i in infos}
            if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                raise WordFileError("not_a_contract_file", "Only PDF and Word (.docx) files can be uploaded.")
            types = z.read("[Content_Types].xml")
            if b"macroEnabled" in types or any(n.lower().endswith("vbaproject.bin") for n in names):
                raise WordFileError(
                    "docx_has_macros",
                    "This Word file contains macros. Save it as a plain .docx and upload it again.",
                )
            if _MAIN_TYPE not in types:
                raise damaged
            _parse(z.read("word/document.xml"))
    except (zipfile.BadZipFile, etree.XMLSyntaxError, NotImplementedError, RuntimeError, EOFError, zipfile.zlib.error) as exc:
        raise damaged from exc


def prepare_word_file(data: bytes) -> PreparedWordFile:
    """Return the file with changes accepted and hidden text removed, and what was found."""
    check_word_file(data)
    out = io.BytesIO()
    log = _Log()
    with zipfile.ZipFile(io.BytesIO(data)) as src, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
        names = src.namelist()
        hidden_styles = _hidden_styles(_parse(src.read("word/styles.xml"))) if "word/styles.xml" in names else set()
        for info in src.infolist():
            content = src.read(info)
            if info.filename.startswith("word/") and info.filename.endswith(".xml"):
                root = _parse(content)
                if root.tag == f"{_W}comments":
                    log.comments += [t for c in root.iter(f"{_W}comment") if (t := _text(c))]
                elif root.tag in _TEXT_PARTS:
                    _accept_changes(root, log)
                    _remove_hidden(root, hidden_styles, log)
                    content = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
            elif info.filename.endswith(".rels"):
                content = _drop_external_links(content)
            dst.writestr(info.filename, content)
    return PreparedWordFile(out.getvalue(), log.findings())


_TEXT_PARTS = {f"{_W}{t}" for t in ("document", "hdr", "ftr", "footnotes", "endnotes")}


@dataclass
class _Log:
    inserted: list[str] = field(default_factory=list)
    deleted: list[str] = field(default_factory=list)
    hidden: list[str] = field(default_factory=list)
    comments: list[str] = field(default_factory=list)
    authors: set[str] = field(default_factory=set)

    def findings(self) -> list[Finding]:
        found = []
        if self.hidden:
            text = " ".join(self.hidden)
            found.append(
                _finding(
                    "hidden_text",
                    Severity.HIGH,
                    f"Hidden text in the Word file: '{text[:200]}'",
                    "The Word file contains text formatted as hidden, so a reader does not see it on the page. "
                    "It was left out of the analysed text.",
                    {"subtype": "word_hidden_text", "text": text[:500], "text_preview": text[:100]},
                )
            )
        if self.inserted or self.deleted:
            parts = [f"{len(self.inserted)} added", f"{len(self.deleted)} deleted"]
            samples = [f"added '{t[:80]}'" for t in self.inserted[:2]] + [f"deleted '{t[:80]}'" for t in self.deleted[:2]]
            by = f" by {', '.join(sorted(self.authors)[:5])}" if self.authors else ""
            found.append(
                _finding(
                    "tracked_changes",
                    Severity.MEDIUM,
                    f"Unaccepted tracked changes ({', '.join(parts)}){by}: {'; '.join(samples)}",
                    "The Word file still has tracked changes, so its wording is not final. The analysis reads the "
                    "text as if every change had been accepted: added text is included and deleted text is not.",
                    {
                        "inserted_count": len(self.inserted),
                        "deleted_count": len(self.deleted),
                        "inserted": [t[:300] for t in self.inserted[:20]],
                        "deleted": [t[:300] for t in self.deleted[:20]],
                    },
                )
            )
        if self.comments:
            n = len(self.comments)
            found.append(
                _finding(
                    "word_comments",
                    Severity.LOW,
                    f"{n} comment{'s' if n != 1 else ''} in the Word file: '{self.comments[0][:150]}'",
                    "The Word file has review comments in the margin. They are not part of the contract and were not analysed.",
                    {"count": n, "comments": [t[:300] for t in self.comments[:20]]},
                )
            )
        return found


def _finding(ftype: str, severity: Severity, evidence: str, explanation: str, details: dict) -> Finding:
    return Finding(
        module=FORENSICS_MODULE, type=ftype, severity=severity,
        evidence=evidence[:600], explanation=explanation, details=details,
    )


def _parse(content: bytes) -> etree._Element:
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)
    root = etree.fromstring(content, parser)
    if root.getroottree().docinfo.doctype:  # Word never writes one; entity tricks need one
        raise etree.XMLSyntaxError("document type declaration", 0, 0, 0)
    return root


def _text(node: etree._Element) -> str:
    return "".join(t.text or "" for t in node.iter(f"{_W}t", f"{_W}delText")).strip()


def _remove(node: etree._Element) -> None:
    parent = node.getparent()
    if parent is not None:
        parent.remove(node)


def _accept_changes(root: etree._Element, log: _Log) -> None:
    def note(node: etree._Element, texts: list[str], text: str) -> None:
        if text:
            texts.append(text)
            if author := node.get(f"{_W}author"):
                log.authors.add(author)

    for row_mark in list(root.iterfind(f".//{_W}trPr/{_W}del")):
        row = row_mark.getparent().getparent()
        note(row_mark, log.deleted, _text(row))
        _remove(row)
    for tag in ("del", "moveFrom"):
        for node in list(root.iter(f"{_W}{tag}")):
            note(node, log.deleted, _text(node))
            _remove(node)
    for tag in ("ins", "moveTo"):
        for node in list(root.iter(f"{_W}{tag}")):
            note(node, log.inserted, _text(node))
            parent = node.getparent()
            if parent is None:
                continue
            at = parent.index(node)
            parent[at : at + 1] = list(node)


def _is_on(props: etree._Element | None, name: str) -> bool:
    node = props.find(f"{_W}{name}") if props is not None else None
    return node is not None and node.get(f"{_W}val") in _ON


def _hidden_styles(styles: etree._Element) -> set[str]:
    """Ids of styles that hide text, directly or through the style they are based on."""
    based_on: dict[str, str | None] = {}
    hidden: set[str] = set()
    for style in styles.iter(f"{_W}style"):
        style_id = style.get(f"{_W}styleId") or ""
        parent = style.find(f"{_W}basedOn")
        props = style.find(f"{_W}rPr")
        if _is_on(props, "vanish"):
            hidden.add(style_id)
        elif props is None or props.find(f"{_W}vanish") is None:
            based_on[style_id] = parent.get(f"{_W}val") if parent is not None else None
    changed = True
    while changed:
        newly = {s for s, p in based_on.items() if p in hidden and s not in hidden}
        hidden |= newly
        changed = bool(newly)
    return hidden


def _remove_hidden(root: etree._Element, hidden_styles: set[str], log: _Log) -> None:
    for run in list(root.iter(f"{_W}r")):
        props = run.find(f"{_W}rPr")
        own = props.find(f"{_W}vanish") if props is not None else None
        if own is not None:
            hidden = own.get(f"{_W}val") in _ON
        else:
            run_style = props.find(f"{_W}rStyle") if props is not None else None
            para = next(run.iterancestors(f"{_W}p"), None)
            para_style = para.find(f"{_W}pPr/{_W}pStyle") if para is not None else None
            hidden = any(s is not None and s.get(f"{_W}val") in hidden_styles for s in (run_style, para_style))
        # Word also hides field codes this way; only runs that carry text matter
        if hidden and (text := _text(run)):
            log.hidden.append(text)
            _remove(run)


def _drop_external_links(content: bytes) -> bytes:
    """Remove links that make a converter fetch something (templates, linked images). Hyperlinks stay."""
    root = _parse(content)
    for rel in list(root):
        if rel.get("TargetMode") == "External" and not (rel.get("Type") or "").endswith("/hyperlink"):
            root.remove(rel)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
