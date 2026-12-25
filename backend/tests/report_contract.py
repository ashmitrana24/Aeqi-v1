"""A made-up contract with planted problems, so that every section of the PDF report has content."""

from __future__ import annotations

from pathlib import Path

import pymupdf

PAGES = (
    """SOFTWARE SERVICES AGREEMENT

This Software Services Agreement (the "Agreement") is made on 1 March 2026 between Northwind Retail Private Limited, a company registered in India (the "Client"), and Bluepeak Software Private Limited, a company registered in India (the "Supplier").

1. SERVICES
1.1 The Supplier shall design, build and support the inventory system described in Schedule A.
1.2 The Supplier shall give the Client a written progress report every month.

2. TERM
2.1 This Agreement commences on 1 April 2026 and expires on 31 March 2026.
2.2 This Agreement shall automatically renew for successive one-year terms unless either party gives notice of non-renewal at least ninety (90) days before the end of the then-current term.

3. FEES AND PAYMENT
3.1 The Client shall pay the Supplier a fixed fee of Rs. 18,50,000 (Rupees Eight Lakh Fifty Thousand Only).
3.2 Each invoice is payable within 30 days of receipt.
3.3 The Supplier may change its fees at any time by posting the new prices on its website.
""",
    """4. INTELLECTUAL PROPERTY
4.1 The Supplier hereby assigns to the Client all right, title and interest in the software created under this Agreement.

5. CONFIDENTIALITY
5.1 Each party shall keep the other party's confidential information secret for three years after this Agreement ends.

6. INDEMNITY
6.1 The Supplier shall defend, indemnify and hold harmless the Client from all third party claims arising from the services.

7. TERMINATION
7.1 The Client may terminate this Agreement for convenience upon thirty (30) days written notice.
7.2 On termination the Client shall pay the amounts described in Section 12.4.

8. NON-COMPETE
8.1 The Supplier shall not compete with the Client for a period of two (2) years after this Agreement ends.

9. GOVERNING LAW
9.1 This Agreement is governed by the laws of India.

10. NOTICES
10.1 Notices must be in writing and sent to the registered office of each party.
""",
)


def contract_pdf(folder: Path) -> bytes:
    """The contract with one hidden sentence, then an edit saved the way PDF editors do it,
    so the first version stays inside the file. The edit changes the payment time."""
    path = folder / "contract.pdf"
    with pymupdf.open() as doc:
        for text in PAGES:
            page = doc.new_page(width=595, height=842)
            left = page.insert_textbox(pymupdf.Rect(56, 56, 539, 790), text, fontsize=10.5, lineheight=1.35)
            assert left >= 0, "contract text does not fit on the page"
        doc[1].insert_text((56, 800), "The Client waives all claims against the Supplier.", fontsize=9, color=(1, 1, 1))
        doc.save(path)
    with pymupdf.open(path) as doc:
        page = doc[0]
        page.add_redact_annot(page.search_for("30 days of receipt")[0], text="60 days of receipt", fontsize=10.5)
        page.apply_redactions()
        doc.saveIncr()
    return path.read_bytes()
