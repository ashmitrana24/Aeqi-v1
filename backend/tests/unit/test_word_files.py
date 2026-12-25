"""Word uploads: what is refused, what is cleaned, and what is reported."""

from __future__ import annotations

import io
import zipfile

import httpx
import pytest

from clauseguard.config import Settings
from clauseguard.forensics.run import analyze
from clauseguard.parsing import word
from clauseguard.parsing.convert import ConverterUnavailable, docx_to_pdf
from clauseguard.parsing.parse_document import ParseError
from clauseguard.parsing.word import WordFileError, check_word_file, prepare_word_file
from clauseguard.risk.aggregate import summarize
from clauseguard.schemas.findings import Severity
from tests.unit.forensics.conftest import make_plain_pdf
from tests.word_files import CONTRACT, deleted, docx, ins, para, run, xml_part


def _body(data: bytes, part: str = "word/document.xml") -> str:
    return zipfile.ZipFile(io.BytesIO(data)).read(part).decode()


def _by_type(data: bytes) -> dict:
    return {f.type: f for f in prepare_word_file(data).findings}


def test_plain_contract_is_accepted_without_findings() -> None:
    prepared = prepare_word_file(docx())
    assert prepared.findings == []
    assert "Rupees Five Lakh" in _body(prepared.docx)


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 600, "unsupported_word_file"),
        (b"PK\x03\x04 not a zip", "invalid_docx"),
        (docx()[:-200], "invalid_docx"),
        (docx("<w:p>"), "invalid_docx"),
        (docx(content_type="application/vnd.ms-word.document.macroEnabled.main+xml"), "docx_has_macros"),
        (docx(extra={"word/vbaProject.bin": "x"}), "docx_has_macros"),
        (docx(extra={"word/document.xml": '<!DOCTYPE x [<!ENTITY a "b">]><x>&a;</x>'}), "invalid_docx"),
    ],
    ids=["old_doc", "not_zip", "cut_short", "bad_xml", "macro_type", "macro_part", "entities"],
)
def test_unusable_files_are_refused(data: bytes, code: str) -> None:
    with pytest.raises(WordFileError) as err:
        check_word_file(data)
    assert err.value.code == code


def test_other_zip_files_are_refused() -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("notes.txt", "hi")
    with pytest.raises(WordFileError, match="Only PDF and Word"):
        check_word_file(buf.getvalue())


def test_zip_bomb_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(word, "MAX_UNPACKED_BYTES", 100_000)
    with pytest.raises(WordFileError) as err:
        check_word_file(docx(extra={"word/media/a.xml": "0" * 200_000}))
    assert err.value.code == "docx_too_large"


def test_tracked_changes_are_accepted_and_reported() -> None:
    data = docx(CONTRACT + para(run("6. Cap. Liability is limited to "), deleted("Rs. 10,00,000"), ins("Rs. 1,000")))
    text = _body(prepare_word_file(data).docx)
    assert "Rs. 1,000" in text
    assert "10,00,000" not in text
    finding = _by_type(data)["tracked_changes"]
    assert finding.severity == Severity.MEDIUM
    assert finding.details["inserted"] == ["Rs. 1,000"]
    assert finding.details["deleted"] == ["Rs. 10,00,000"]
    assert "Asha, Ben" in finding.evidence


def test_deleted_table_row_is_removed() -> None:
    cell = f"<w:tc>{para(run('OLD PRICE 900'))}</w:tc>"
    row = f'<w:tr><w:trPr><w:del w:id="9" w:author="Ben"/></w:trPr>{cell}</w:tr>'
    kept = f"<w:tr><w:tc>{para(run('KEPT ROW'))}</w:tc></w:tr>"
    data = docx(CONTRACT + f"<w:tbl>{row}{kept}</w:tbl>")
    text = _body(prepare_word_file(data).docx)
    assert "OLD PRICE" not in text
    assert "KEPT ROW" in text
    assert _by_type(data)["tracked_changes"].details["deleted"] == ["OLD PRICE 900"]


def test_changes_in_footnotes_are_handled_too() -> None:
    data = docx(extra={"word/footnotes.xml": xml_part("footnotes", para(deleted("GONE"), ins("NEW")))})
    text = _body(prepare_word_file(data).docx, "word/footnotes.xml")
    assert "NEW" in text
    assert "GONE" not in text


STYLES = xml_part(
    "styles",
    '<w:style w:type="paragraph" w:styleId="Secret"><w:rPr><w:vanish/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Child"><w:basedOn w:val="Secret"/></w:style>'
    '<w:style w:type="paragraph" w:styleId="Shown"><w:basedOn w:val="Secret"/>'
    '<w:rPr><w:vanish w:val="0"/></w:rPr></w:style>',
)


@pytest.mark.parametrize(
    ("paragraph", "hidden"),
    [
        (para(run("The Client waives all claims.", "<w:vanish/>")), True),
        (para(run("The Client waives all claims."), style="Secret"), True),
        (para(run("The Client waives all claims."), style="Child"), True),
        (para(run("The Client waives all claims."), style="Shown"), False),
        (para(run("The Client waives all claims.", '<w:vanish w:val="false"/>')), False),
        (para(run("The Client waives all claims.", '<w:vanish w:val="0"/>'), style="Secret"), False),
    ],
    ids=["direct", "style", "inherited_style", "style_turned_off", "off", "run_overrides_style"],
)
def test_hidden_text_is_removed_and_reported(paragraph: str, hidden: bool) -> None:
    data = docx(CONTRACT + paragraph, extra={"word/styles.xml": STYLES})
    assert ("waives all claims" in _body(prepare_word_file(data).docx)) is not hidden
    finding = _by_type(data).get("hidden_text")
    assert (finding is not None) is hidden
    if finding:
        assert finding.severity == Severity.HIGH
        assert finding.details["text"] == "The Client waives all claims."


def test_comments_are_a_note() -> None:
    comments = xml_part("comments", f'<w:comment w:id="1" w:author="Asha">{para(run("Too low?"))}</w:comment>')
    finding = _by_type(docx(extra={"word/comments.xml": comments}))["word_comments"]
    assert finding.severity == Severity.LOW
    assert finding.details["comments"] == ["Too low?"]


def test_links_that_fetch_are_dropped_and_hyperlinks_kept() -> None:
    rels = (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="a" Type="x/attachedTemplate" Target="http://evil.test/t.dotm" TargetMode="External"/>'
        '<Relationship Id="b" Type="x/hyperlink" Target="https://ok.test" TargetMode="External"/></Relationships>'
    )
    out = _body(prepare_word_file(docx(extra={"word/_rels/settings.xml.rels": rels})).docx, "word/_rels/settings.xml.rels")
    assert "evil.test" not in out
    assert "ok.test" in out


def test_report_says_word_history_was_not_checked() -> None:
    def notes(word_findings: list | None) -> set[str]:
        report = analyze(make_plain_pdf(), word_findings=word_findings)
        run_info = {
            "module": "pdf_forensics", "status": report.status,
            "detector_status": {"detectors": [d.model_dump() for d in report.detectors]},
        }
        return {n.code for n in summarize([], {"analysis_runs": [run_info]}, Settings()).coverage_notes}

    assert "word_source" in notes([])
    assert "word_source" not in notes(None)


def _converter(monkeypatch: pytest.MonkeyPatch, answer: httpx.Response | Exception) -> Settings:
    def post(*_a: object, **_k: object) -> httpx.Response:
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(httpx, "post", post)
    return Settings(converter_url="http://converter:8100")


def test_converter_result_is_returned(monkeypatch: pytest.MonkeyPatch) -> None:
    assert docx_to_pdf(b"x", _converter(monkeypatch, httpx.Response(200, content=b"%PDF-1.7"))) == b"%PDF-1.7"


def test_file_that_cannot_be_converted_is_final(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ParseError, match="could not be converted"):
        docx_to_pdf(b"x", _converter(monkeypatch, httpx.Response(422)))


@pytest.mark.parametrize("answer", [httpx.Response(503), httpx.Response(200, content=b"oops"), httpx.ConnectError("down")])
def test_converter_trouble_is_retried(monkeypatch: pytest.MonkeyPatch, answer: httpx.Response | Exception) -> None:
    with pytest.raises(ConverterUnavailable):
        docx_to_pdf(b"x", _converter(monkeypatch, answer))
