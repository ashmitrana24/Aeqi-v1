"""Small HTTP service around LibreOffice: POST a DOCX to /convert, get a PDF back.

Status codes tell the worker whether to try again:
422 = this file cannot be converted; 503 = busy or restarting, try again later.
"""

from __future__ import annotations

import os
import signal
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8100
MAX_BYTES = int(os.environ.get("MAX_BYTES") or 25 * 1024 * 1024)
TIMEOUT_SECONDS = int(os.environ.get("TIMEOUT_SECONDS") or 90)
_one_at_a_time = threading.Lock()


def convert(data: bytes) -> bytes | None:
    """Return the PDF, or None if LibreOffice cannot convert the file in time."""
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "input.docx"
        source.write_bytes(data)
        process = subprocess.Popen(
            [
                "soffice", "--headless", "--norestore", "--nolockcheck", "--nodefault",
                f"-env:UserInstallation=file://{tmp}/profile",  # nothing is kept between files
                "--infilter=MS Word 2007 XML",
                "--convert-to", "pdf:writer_pdf_Export",
                "--outdir", tmp, str(source),
            ],
            env={"PATH": os.environ["PATH"], "HOME": tmp, "LANG": "C.UTF-8"},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        try:
            process.wait(timeout=TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            return None
        finally:
            try:  # soffice starts child processes: stop the whole group
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
        pdf = Path(tmp) / "input.pdf"
        return pdf.read_bytes() if pdf.exists() else None


class Handler(BaseHTTPRequestHandler):
    def _reply(self, status: int, body: bytes = b"", content_type: str = "text/plain") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        self._reply(200 if self.path == "/healthz" else 404)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        if self.path != "/convert" or not 0 < length <= MAX_BYTES:
            self.close_connection = True
            self._reply(404 if self.path != "/convert" else 413)
            return
        data = self.rfile.read(length)
        if not _one_at_a_time.acquire(timeout=TIMEOUT_SECONDS):
            self._reply(503)
            return
        try:
            pdf = convert(data)
        finally:
            _one_at_a_time.release()
        if pdf is None:
            self._reply(422)
        else:
            self._reply(200, pdf, "application/pdf")


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
