# ClauseGuard Landing Page Honesty & Claims Audit

This document audits every factual claim, numerical metric, feature description, and privacy statement appearing on the ClauseGuard landing page. Each claim is verified against backend modules, evaluation benchmarks (`README.md`), unit/integration test suites, or architectural decisions (`DECISIONS.md`).

Claims are classified into three statuses:
- **`SUPPORTED`**: Verified by working backend code, automated tests, or benchmark results in `README.md`.
- **`UNSUPPORTED`**: Template artifact or exaggerated claim lacking implementation backing; replaced or removed.
- **`OUTDATED`**: Legacy phrasing (e.g. claiming to "detect fraud" or "guarantee legality"); updated to honest phrasing ("flags items for human review").

---

## 1. Core Product & Purpose Claims

| Claim / Copy | Previous Text | Audit Status | Grounding & Module Reference | Corrected Copy on Landing Page |
| :--- | :--- | :--- | :--- | :--- |
| **Product Purpose** | *"Detect fraudulent alterations and illegal terms."* | **OUTDATED** | Cannot detect legal intent or guarantee legality. Module 3 & 4 flag structural and semantic discrepancies. | *"Flags items for human review. Does not detect fraud or provide legal advice."* |
| **Product Name** | Mixed ("Extend", "Aeqi", "clause-front") | **OUTDATED** | Workspace specification: ClauseGuard is the product; Aeqi is the conversational assistant. | Uniformly renamed product to **ClauseGuard**; assistant to **Aeqi**. |
| **Legal Status** | Implied legal certainty / compliance audit. | **OUTDATED** | `docs/auth-api.md` & `README.md`: student research prototype. | *"ClauseGuard is an educational student research project. Not legal advice."* |
| **Language Support** | Implied universal document support. | **UNSUPPORTED** | Module 2 parser (`parsing/`) and Module 5 classifier are trained on English commercial agreements. | Added explicit **Limits** section: *"Optimized for English language contracts only."* |
| **Scanned PDF Handling** | Implied perfect visual extraction on all PDFs. | **OUTDATED** | Module 2 detects `needs_ocr` and runs PyMuPDF OCR, but heavily degraded scans have degraded accuracy. | Added explicit **Limits** notice: *"Scanned and degraded PDFs are limited by OCR extraction quality."* |

---

## 2. Quantitative & Numerical Benchmark Claims

| Metric Claim | Template Value | Audit Status | README Benchmark & Test Evidence | Corrected Value & Text on Landing Page |
| :--- | :--- | :--- | :--- | :--- |
| **PDF Forensics Precision** | Arbitrary template graph (95.7%) | **SUPPORTED** | `README.md` Module 3: **100.0% precision & 100.0% recall** on `labels.jsonl` tamper benchmark (`tests/unit/test_forensics.py`). | **100.0%** precision on structural PDF forgery benchmarks. |
| **Clean False Positive Rate** | Unspecified | **SUPPORTED** | `README.md` Module 3 & 4: **0.00%** false alarms on 120 clean synthetic contract baseline. | **0.00%** false positive rate on clean baseline contracts. |
| **Figure/Word Mismatch Recall** | Fabricated lift (+28.4 pts) | **SUPPORTED** | `README.md` Module 4 table: **100.0%** recall (33/33 flagged) on `amount_figure_only` tampering (`test_amount_discrepancy.py`). | **100.0%** recall on numeric figure vs. written word discrepancies. |
| **Date Inversion & Shift Recall** | Arbitrary score (99.2%) | **SUPPORTED** | `README.md` Module 4 table: **100.0%** recall (34/34 flagged) on `date_shift` tampering (`test_dates.py`). | **100.0%** recall on chronological date conflict and order inversions. |
| **Party Swap Anomaly Recall** | Fabricated score (90.5%) | **SUPPORTED** | `README.md` Module 4 table: **85.1%** recall (40/47 flagged) on synthetic party swaps (`test_parties.py`). | **85.1%** recall on undefined party and party swap anomalies. |
| **Unseen CUAD Generalization** | Competitor bars (Gemini 89%, Azure 88%) | **SUPPORTED** | `README.md` Module 4: **87.0%** low-risk baseline on 100 unseen real-world CUAD agreements. | **87.0%** verified low-risk classification across 100 unseen real CUAD contracts. |
| **Pipeline Throughput** | "4.2s per 40 pages" | **SUPPORTED** | `README.md` Module 2: **2,653 docs/min** across 3 worker processes on synthetic PDF contracts (`test_worker_reliability.py`). | Benchmarked at **2,653 documents/min** distributed throughput. |

---

## 3. Privacy, Architecture & AI Claims

| Architectural Feature | Template Claim | Audit Status | Backend Implementation Reference | Corrected Copy on Landing Page |
| :--- | :--- | :--- | :--- | :--- |
| **Local vs Cloud AI** | *"Zero third-party AI. 100% air-gapped."* | **OUTDATED** | Backend supports pluggable LLM provider (`LLM_PROVIDER=openai_compat` or `anthropic` or `fake` in `.env`). | *"Local parsing and rule verification by default. Optional cloud assistant requires explicit user consent before sending text."* |
| **Masking & Privacy** | None stated | **SUPPORTED** | `docs/ask-api.md`: Identifiers and parties are masked before cloud LLM retrieval; invisible/hidden text is never transmitted. | *"When cloud assistant is enabled, entity identifiers are masked and hidden text is never sent."* |
| **Session & Storage Security** | Standard marketing claims | **SUPPORTED** | `docs/auth-api.md`: Argon2id password hashing, PostgreSQL server sessions, double-submit CSRF, SHA-256 content-addressed deduplicated storage. | *"Argon2id hashing, revocable PostgreSQL server sessions, double-submit CSRF protection, and SHA-256 deduplicated storage."* |
| **User Data Isolation** | Enterprise cloud multi-tenancy | **SUPPORTED** | `docs/auth-api.md` & `test_user_isolation.py`: strict 404 policy on unowned documents; bulk and cascade account purge endpoints. | *"Strict 404 multi-tenant data isolation. You can purge all documents or delete your account at any time."* |

---

## 4. Assistant & Interactive Elements

| Element | Template State | Audit Status | Requirement & Rule | Implementation |
| :--- | :--- | :--- | :--- | :--- |
| **Aeqi Assistant Card** | Live chat widget / prompt mock | **OUTDATED** | Rule: *"The assistant card on the landing page may say it is available once signed in; do not show a live chat on the landing page."* | Assistant card displays: *"Aeqi Assistant (available once signed in). Ask grounded questions about flagged clauses with exact citations."* Live interactive chat widget omitted from landing page. |
| **Disclaimer Constants** | Dispersed ad-hoc text | **OUTDATED** | Rule: *"Put all privacy and disclaimer strings in one constants file."* | Consolidated into `frontend/src/lib/constants/disclaimers.ts` (`PRODUCT_NAME`, `ASSISTANT_NAME`, `DISCLAIMERS`). |
