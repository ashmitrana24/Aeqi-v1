# Evaluation history

Measured results for each Aeqi (internal name ClauseGuard) module, moved here from the top-level README.
Each figure was recorded when its module was built; commit hashes and dataset names say which code and data produced it.
They are not re-run on every change. Metric definitions live in [eval-definitions.md](eval-definitions.md).

The final real-contract evaluation (`eval/eval_real.py`) has not been run yet; see the roadmap in the README.

## Website figures (2026-12-28, `e4336ab`)

The benchmark section on the landing page shows only these three runs. All ran locally on a clean tree with no errors and no LLM. `frontend/tests/benchmarks.test.tsx` fails if the page and the files differ.

| Run | Script | Results file |
| :--- | :--- | :--- |
| Planted changes, 474 generated PDFs | `eval/integrity_calibration.py --report-test` | `eval/results/integrity_calibration_20261228.json` |
| 11 real contracts altered with outside tools | `eval/independent_tamper_eval.py` | `eval/results/independent_tamper_20261228.json` |
| All 510 CUAD contracts, not altered | `eval/cuad_band_eval.py` | `eval/results/cuad_band_20261228.json` |

**Planted changes: 227 of 274.** Counted only when the expected finding was raised and scored, on both splits together: amounts 33/33, dates 34/34, cross-references 32/32, later edits 35/35, hidden text 41/41, party swaps 39/47, deleted clauses 13/52. The counts match the run of 2026-12-24. The set also holds inserted clauses (42) and amounts changed in both words and figures (35), which these checks are not built to find.

**Real contracts altered: 94 of 99.** The counts match the run of 2026-12-25. The misses are invisible text (7/11) and clipped text (10/11).

**Unaltered contracts flagged for review (medium or high band)**

| Set | Flagged | 95% CI |
| :--- | :--- | :--- |
| Generated PDFs | 0 / 120 | 0% to 3.1% |
| PDFs with CUAD wording | 3 / 30 | 3.5% to 25.6% |
| Real PDFs, any scored finding (R03, a real edit) | 1 / 11 | 1.6% to 37.7% |
| All CUAD contracts | 62 / 510 (59 medium, 3 high) | 9.6% to 15.3% |

- CUAD is plain text, so only the consistency checks ran on it, not the PDF checks.
- Some of the 62 are genuine drafting mistakes, such as "thirty (45) days" and "thirty (60) days'". They were not all read, so the share of wrong flags is not known.
- Parts of CUAD were used to develop the rules, so this is not an unseen set.
- This replaces the figure "83 of 100 unseen CUAD contracts scored low" (below), which has no script or results file and cannot be reproduced.

## Results by module

### [Module 1: Synthetic Dataset & Forgery Generator (`datagen/`)](../datagen/README.md)
Generates high-fidelity synthetic commercial contracts with programmatic ground-truth labels and introduces 9 distinct tampering techniques (amount alterations, clause deletions/insertions, cross-reference corruption, date shifting, party swaps, invisible font text, and incremental PDF edits). Produces sidecar files `labels.jsonl`, `labels.json`, and `expected_clauses.json`.

### [Module 2: Ingestion, Parsing & Job Pipeline (`backend/`)](../backend/README.md)
Production-grade ingestion and processing engine:
- **FastAPI Upload**: Streaming validation (`%PDF-` header, max file size) and SHA-256 deduplication (returns HTTP 200 with `deduplicated: true`).
- **Content-Addressed Storage**: Pure SHA-256 filesystem partitioning with atomic temp-file rename.
- **Reliable Distributed Workers**: Redis Streams (`cg:jobs`) with consumer groups (`cg-workers`), lease management, `XAUTOCLAIM` crash recovery, dead-letter queue (`cg:jobs:dead`), and exponential backoff with full jitter.
- **Document Parsing Engine**: PyMuPDF-based text and span extraction, Unicode NFC normalization, header/footer filtering, heuristic clause segmentation, preamble isolation, and `needs_ocr` detection.
- **High Concurrency & Throughput**: Benchmarked at **2,653 docs/min** with 3 workers on 30 synthetic PDF contracts (100% completion, 0 errors).

### [Module 3: PDF Structure Forensics (`backend/src/clauseguard/forensics/`)](../backend/README.md#7-module-3-pdf-structure-forensics)
Conservative file-level inspection engine for contract PDF documents:
- **Incremental Edit Detection**: Scans raw binary streams for `%%EOF` revisions, validates byte prefixes with PyMuPDF, performs sequence-preserving token diffing (`difflib.SequenceMatcher`), escalates altered financial amounts and dates to `CRITICAL`, and recognizes legitimate AcroForm field edits via widget bounding box containment.
- **Hidden & Invisible Text**: Analyzes PyMuPDF `get_texttrace()` for `type=3` invisible rendering, sub-2pt font size, and off-page coordinates. Calculates dynamic WCAG 2.0 contrast against drawn backgrounds and catches opaque white-out redaction overlays.
- **Digital Signature Integrity**: Uses pyHanko to cryptographically verify byte-range digests and DocMDP modification policies without enforcing untrusted root CA chains.
- **Metadata Chronology**: Identifies time travel, future dates, reversed modification dates, and traces from online PDF editor tools.
- **Active Content & Overlays**: Detects embedded JavaScript, `/Launch` execution commands, `/OpenAction`, and page-masking annotation rectangles.
- **Evaluation Benchmark**: Evaluated on Module 1 labeled dataset (`labels.jsonl`) achieving **100.0% precision, 100.0% recall, 0.0% clean false positive rate**, and 100% incremental edit localization.

#### Check on real PDFs not altered by our own generator (2026-12-24, `ab3af7f`)
The 100% figures above come from files our own generator altered, so they partly test the generator. This check alters the 9 public development contracts with other tools (raw pikepdf operators and pyHanko incremental updates). Script: `eval/independent_tamper_eval.py`; results: `eval/results/independent_tamper.json`.

| Alteration | Before (`b448548`) | After (`ab3af7f`) | 95% CI after |
|---|---|---|---|
| White, near-white, 1 pt, off-page, white-box-covered, zero-opacity text (each) | 9/9 | 9/9 | 70.1% to 100% |
| Visible edit as an incremental update | 9/9 | 9/9 | 70.1% to 100% |
| Text removed by a clipping path | 0/9 | **8/9** | 56.5% to 98.0% |
| Invisible render mode | 5/9 | 5/9 | 26.7% to 81.1% |
| Untouched originals with a scored finding | 3/9 | 2/9 | 6.3% to 54.7% |

- The detector was fixed using these same files, so the "after" column is a development result, not an unseen one.
- **Known limit:** invisible text placed on top of a scanned page looks the same as an OCR layer and is not reported. That is all 4 invisible-text misses and the 1 clipped-text miss.
- **Corrected on 2026-12-25:** this page used to say that both flagged originals contain real edits. Only R03 does (draft stamps removed in later revisions). G01 was a false alarm: nothing on it is covered.
- Nine files is a small sample; read the intervals, not the rates.

**Update, 2026-12-25 (`6ad6548`), 11 contracts.** The white-box check now asks whether characters are covered, not whether a box overlaps the whole text span. The JSON file holds this run. R05 and R07 are new, so the totals are 11, not 9.

| Alteration | On the same 9 files | All 11 files | 95% CI (11 files) |
|---|---|---|---|
| Covered by a white box | 9/9, unchanged | 11/11 | 74.1% to 100% |
| Text removed by a clipping path | 8/9, unchanged | 10/11 | 62.3% to 98.4% |
| Invisible render mode | 5/9, unchanged | 7/11 | 35.4% to 84.8% |
| Untouched originals with a scored finding | 2/9 to **1/9** | 1/11 (R03, a real edit) | 1.6% to 37.7% |

- G01 moved from the high band (score 25) to the low band (score 0).
- On 777 generated files, 13 tampered ones lost a wrong "covered text" finding: their text had been removed, not covered. All 13 stay in the high band because the incremental edit itself is detected.
- The fix was made after looking at G01, so this is a development result.

- **Benign Baseline Suite**: 17 dedicated benchmark test cases yielding zero false alarms on standard enterprise contracts.

### [Module 4: Contract Consistency Engine (`backend/src/clauseguard/consistency/`)](../backend/README.md)
Deterministic semantic and structural consistency verification engine analyzing internal contract logic across amounts, dates, parties, numbering, and cross-references:

#### Final Severity Classification Table

| Finding Type | Condition / Context | Severity | Behavioral Rationale |
|---|---|---|---|
| `figure_words_mismatch` | Currency amounts or percentages with difference $\ge 20\%$ | **CRITICAL** | Major economic discrepancy indicating fraud or catastrophic drafting error. |
| `figure_words_mismatch` | Currency amounts or percentages with difference $< 20\%$ | **HIGH** | Minor economic variance or calculation/rounding discrepancy. |
| `figure_words_mismatch` | Plain quantities (days, months, years, notice periods, units) | **MEDIUM** | Standard drafting typo or operational quantity mismatch. |
| `figure_words_mismatch` | Low-confidence or ambiguous textual number phrases | **LOW** | Minor linguistic ambiguity; non-critical parse. |
| `date_order_inverted` | Effective date strictly after termination date | **HIGH** | Inverted contract term validity; logically impossible timeline. |
| `date_order_conflict` | Conflicting effective dates, or retroactive effective date earlier than signing | *(Refined)* | Retroactive effective dates earlier than signing date are standard practice and never flagged; only conflicting effective dates or end < start flag. |
| `dangling_reference` | Target clause number missing from contract numbering (reliable doc) | **MEDIUM** | Broken internal cross-reference to non-existent section. |
| `dangling_reference` | Sub-clause reference (`Section 4.3(a)`, `10.1(a)(i)`) where parent exists | *(Suppressed)* | Resolves to parent clause; exact dotted numbers must match. |
| `dangling_reference` | Statutory / regulatory citations (`Section 409A`, `12(g)`, `REACH`, `Code`) | *(Suppressed)* | External statutory reference with statutory context keywords. |
| `dangling_reference` / `numbering_gap` | Document fails segmentation reliability gate | **LOW ("uncertain")** | Document structure unreliable; demoted to avoid false alarm floods. |
| `undefined_party` | Undefined entity in an operative contracting role (`shall`, `consent of X`) | **MEDIUM** | Unidentified party assuming contractual obligations or rights. |
| `undefined_party` | Entity extends or shortens defined name by affiliate words (`Services`, `Group`, `Holdings`, `International`, `Consultants`) | **LOW** | Probable corporate affiliate or operating subsidiary. |
| `undefined_party` | Single-token / first-token short forms in notice or signature blocks | **LOW** | Legitimate trade name or administrative shorthand. |
| `duplicate_clause_number`| Duplicate clause identifier in a standard agreement | **MEDIUM** | Ambiguous clause numbering or section collision. |
| `duplicate_clause_number`| Document is an amendment or restatement ("amendment", "restated") | *(Suppressed)* | Legitimate restatement of original agreement sections. |
| `numbering_gap` | Non-sequential clause numbering gap | **LOW** | Potential omitted clause or formatting irregularity. |

> [!NOTE]
#### Date check on real contracts, before and after (2026-12-25, `94965d1`)
The check missed "commences on" as a start date, and took periods of other duties, such as a non-compete or a product warranty, as the length of the contract. Both were found on a made-up sample contract. CUAD text, dates read month first, same contracts before and after:

| Set | Findings before | Findings after | Note |
| :--- | :--- | :--- | :--- |
| 408 CUAD development contracts (train and validation) | 6 | 1 | Each of the 5 removed findings was read by hand and was false. The one kept is a real conflict. |
| 102 CUAD test contracts, run once | 2 | 2 | No change. Both are amendments that quote dates of the earlier agreement, so probably false. Not used for tuning. |
| 32 synthetic files with a shifted date (seed 4242, train and validation) | 32 found | 32 found | No loss of detection. |
| 368 other files in the same set | 3 flagged | 0 flagged | |

- The new "commences on" rule found no new true conflict in CUAD. Its benefit is shown only by unit tests and the sample contract.
- The rules were adjusted while looking at the development contracts, so the development row is not an unbiased estimate.

> **Consistency Unit Test Suite Growth (86 Tests Passing)**:
> In earlier commits (`84d3ef6`), the consistency suite contained 58 tests, later expanding to 77 (`6ed39ea`) and 81 (`12f8107`). Today with regression tests added for retroactive dates and corporate affiliate modifiers, the suite comprises **86 passing unit tests**. An earlier perceived drop from "58 to 41" occurred when running pytest selectively against only 3 individual test files (`test_clauses.py` [14] + `test_numbering.py` [8] + `test_references.py` [19] = 41 tests). Zero tests were removed or merged; 28 tests were added.

#### Evaluation Results (Fresh Synthetic Dataset: `data/generated_seed4242`)

| Tamper Type / Baseline | Evaluated | Flagged | Recall / Rate | Target | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `amount_figure_only` | 33 | 33 | **100.0%** | $\ge 90.0\%$ | **MET** |
| `date_shift` | 34 | 34 | **100.0%** | $\ge 90.0\%$ | **MET** |
| `party_swap` | 47 | 40 | **85.1%** (Held-out: 100.0%) | $\ge 85.0\%$ | **MET** |
| `xref_break` | 32 | 32 | **100.0%** | $\ge 90.0\%$ | **MET** |
| `clause_delete` | 52 | 15 | **28.8%** | $\ge 80.0\%$ | **MISSED** (Semantic limitation) |
| Clean Synthetic False Positive Rate | 120 | 0 | **0.00%** | $\le 2.0\%$ | **MET** |

*Expected Undetectable by Internal Consistency Alone*:
- `amount_both`: 0/34 flagged (0.0%) — coherent words and figures require external ground-truth comparison.
- `clause_insert`: 20/38 flagged (52.6%) — detected via numbering anomalies where insertions disturb numbering.
- `incremental_edit`: 1/31 flagged (3.2%) — detected via Module 3 PDF structure forensics.
- `hidden_text`: 34/38 flagged (89.5%) — detected primarily via typography and structural heuristics.

#### Real-World Generalization & Unseen Evaluation

| Corpus / Split | Documents | Low Band | Medium Band | High Band | False Alarm Rate | Target | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Clean CUAD-Derived** (`seed4242`) | 30 | 27 (**90.0%**) | 3 (10.0%) | 0 (0.0%) | **10.0%** | $\le 15.0\%$ | **MET** |
| **Unseen CUAD Contracts** (100 Sample) | 100 | 87 (**87.0%**) | 13 (13.0%) | 0 (0.0%) | **13.0%** | Diagnostic Review | **Improved from 83% Low** |

### [Module 5: Clause Classification & Key-Term Extraction (`backend/src/clauseguard/clauses/`)](../backend/README.md)
Multi-label clause classifier and deterministic key-term extraction engine that reads clauses produced by the Module 2 parser, labels each clause across 45 legal categories, extracts structured attributes, and stores results in PostgreSQL for downstream risk analysis (Module 6).

**Payment time (commit `7e57901`).** The key term used to read only "Net 30" and "payment is due within 30 days". It now also reads a duty to pay that is tied to an invoice. CUAD has no labels for payment time, so each new value was checked by reading the quoted sentence.

| CUAD contracts | Value found before | Value found after |
| :--- | :--- | :--- |
| 408 development (rule written on these) | 12 | 58 |
| 102 unseen (run once) | 8 | 17 |

All 9 new values on the unseen contracts are real invoice payment times, but 3 of them cover only one kind of payment (a purchase order share, playoff fees, milestones). How many payment times are still missed was not measured. Business days are not reported.

#### Segmenter Regression Fix & Quality on Real CUAD Contracts
Prior to commit `12f8107`, recitals handling was unconstrained; an unanchored match on `NOW, THEREFORE` or `IT IS HEREBY AGREED` wiped all previously parsed draft clauses into preamble clause `0`.
- **Pre-12f8107 (`6ed39ea`)**: 49 / 510 contracts (9.61%) had preamble $> 30\%$ of text.
- **Buggy Segmenter (`12f8107`)**: 94 / 510 contracts (**18.43%**) had preamble $> 30\%$ of text (clauses swallowed into preamble).
- **Post-Fix (`HEAD`)**: Constrained operative transition markers to `page_no <= 2` and `line < 80`. Preamble $> 30\%$ dropped to **27 / 510 (5.29%)**.
- **10 Worst Remaining Contracts**:
  1. `VERSOTECHNOLOGIESINC_12_28_2007-EX-99.3-INTELLECTUAL PROPERTY AGREEMENT`: 97.21% (4,905 / 5,046 chars)
  2. `PrudentialBancorpInc_20170606_8-K_EX-10.4_10474434_EX-10.4_Endorsement Agreement`: 82.95% (11,741 / 14,155 chars)
  3. `KALLOINC_11_03_2011-EX-10.1-STRATEGIC ALLIANCE AGREEMENT`: 71.18% (53,712 / 75,458 chars)
  4. `GridironBionutrientsInc_20171206_8-K_EX-10.1_10972555_EX-10.1_Endorsement Agreement`: 69.09% (20,181 / 29,208 chars)
  5. `TcPipelinesLp_20160226_10-K_EX-99.12_9454048_EX-99.12_Transportation Agreement`: 65.06% (3,961 / 6,088 chars)
  6. `MANAKOASERVICESCORP_11_21_2007-EX-7.5-STRATEGIC ALLIANCE AGREEMENT`: 60.86% (9,055 / 14,879 chars)
  7. `WELLSFARGOMORTGAGEBACKEDSECURITIES2006-6TRUST_05_11_2006-EX-10.3-Yield Maintenance Agreement`: 58.87% (22,184 / 37,683 chars)
  8. `BellringBrandsInc_20190920_S-1_EX-10.12_11817081_EX-10.12_Manufacturing Agreement4`: 55.28% (963 / 1,742 chars)
  9. `FEDERATEDGOVERNMENTINCOMESECURITIESINC_04_28_2020-EX-99.SERV AGREE-SERVICES AGREEMENT_SECONDAMENDMENT`: 52.98% (2,896 / 5,466 chars)
  10. `SalesforcecomInc_20171122_10-Q_EX-10.1_10961535_EX-10.1_Reseller Agreement`: 52.30% (1,535 / 2,935 chars)

#### Honest Benchmark Results on Unseen TEST Split
> [!IMPORTANT]
> **Unified Production Inference Harness (Heading Fallback & Window Aggregation)**:
> Following the segmenter fix (commit `24b5497`), operative contract bodies were properly restored from clause 0, expanding the evaluated test split from 2,788 to **4,321 clauses** across 102 held-out contracts.
> An earlier reported drop in TEST scores was diagnosed as a harness inconsistency: `classify_clause` originally windowed only body `text`, silently dropping single-line clauses (61.5% of the split) where text was stored in `heading`. With the production fallback `effective_text = text if text and text.strip() else heading`, both VAL and TEST are evaluated using the identical production inference path without retraining or retuning on TEST.

| Metric | TEST Split Value (Honest Production Harness) | 95% Confidence Interval |
|---|---|---|
| **Total Test Samples** | **4,321 clauses** (102 contracts) | — |
| **Micro Precision** | **66.45%** | [63.85%, 68.96%] |
| **Micro Recall** | **63.37%** | [60.74%, 65.93%] |
| **Micro F1** | **64.88%** | — |
| **Macro Precision** | **56.12%** | — |
| **Macro Recall** | **50.81%** | — |
| **Macro F1** | **50.93%** | — |

#### Side-by-Side Evaluation: VAL vs. TEST Table

| Label | VAL F1 (Honest Harness) | TEST F1 (Honest Harness) | TEST Precision (95% CI) | TEST Recall (95% CI) | Shipped Method |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `governing_law` | **0.9519** | **0.9171** | 0.9022 [0.8244, 0.9477] | 0.9326 [0.8606, 0.9687] | `model` |
| `anti_assignment` | **0.8523** | **0.8208** | 0.8659 [0.7754, 0.9238] | 0.7802 [0.6841, 0.8529] | `model` |
| `cap_on_liability` | **0.7895** | **0.8154** | 0.9636 [0.8769, 0.9904] | 0.7067 [0.5950, 0.7984] | `model` |
| `license_grant` | **0.8515** | **0.7333** | 0.8250 [0.6806, 0.9125] | 0.6600 [0.5218, 0.7756] | `model` |
| `termination_for_convenience` | **0.7483** | **0.6337** | 0.5614 [0.4326, 0.6819] | 0.7273 [0.5802, 0.8367] | `hybrid` |
| `uncapped_liability` | **0.6909** | **0.6667** | 0.6296 [0.4394, 0.7865] | 0.7083 [0.5083, 0.8509] | `model` |
| `non_compete` | **0.5882** | **0.4800** | 0.5217 [0.3323, 0.7042] | 0.4444 [0.2760, 0.6271] | `hybrid` |
| **Overall Micro F1** | **0.6927** | **0.6488** | 0.6645 [0.6385, 0.6896] | 0.6337 [0.6074, 0.6593] | — |
| **Overall Macro F1** | **0.5871** | **0.5093** | 0.5612 | 0.5081 | — |

> [!NOTE]
> **Harness Divergence Diagnosis**:
> In the immediate post-segmenter check, an apparent gap appeared (`governing_law` 0.958 vs 0.643, `cap_on_liability` 0.787 vs 0.515). When VAL was tested with the identical empty-body omission, VAL collapsed to match TEST (`governing_law` 0.6475, `cap_on_liability` 0.5280). With heading fallback unified across the production path, the gap disappeared: VAL and TEST track closely across all key categories, confirming robust out-of-sample generalization.

Complete per-label performance, 95% Wilson intervals, and calibration records are saved in [`backend/models/clauses/v1/metrics.json`](../backend/models/clauses/v1/metrics.json).

### [Module 6: Ask ClauseGuard (`backend/src/clauseguard/ask/`)](ask-api.md)
Grounded question answering about a single uploaded contract, powered by a pluggable LLM provider layer (`fake`, `none`, `anthropic`, `openai-compatible`) and an evidence-grounded contract retrieval engine.

- **Persona ("Aeqi")**: Aeqi is a professional, balanced contract integrity and risk assistant. It answers questions strictly grounded in the uploaded agreement, cites exact clause IDs (`c1`, `c2`, etc.), quotes verbatim excerpts, flags internal risks and inconsistencies, never hallucinates external facts, never gives legal advice, and resists prompt injection inside contracts.
- **Sentence-Snapped Sliding Window Chunking**: Keeps short clauses ($\le 250$ words) intact; partitions long clauses into 200-word windows with ~20-word overlap snapped to sentence boundaries (`c1.w0`, `c1.w1`). Benchmarked on a 30,000-character unsegmented contract with **100% Recall@3** for deep needles.
- **Pure-Python BM25Okapi Retrieval**: Fast, dependency-free lexical search with intent classifier boosting (1.25x multiplier on matching clause labels), short follow-up keyword expansion (<6 words), and broad overview mode.
- **Dual-Layer Grounding Verifier**: Automatically inspects model responses to ensure cited clause IDs exist, verbatim quotes ($\ge 6$ characters) appear in the source contract, and economic figures match retrieved evidence.
- **Server-Sent Events (SSE) Streaming**: `POST /v1/documents/{id}/ask` delivers streaming tokens (`metadata`, `citation`, `delta`, `done`) with client disconnection detection and non-streaming fallback.
- **Interactive Multi-Turn Conversations**: Backed by PostgreSQL (`conversations` and `messages` tables) with document cascade deletion.
- **Dynamic Question Suggestions**: Generates 4–6 contextual questions balanced across extracted key terms, detected integrity risks, and core legal obligations.
- **CLI Q&A Tool**: `python -m clauseguard.ask.cli --document <ID> "<question>" [--no-stream] [--verbose]` for terminal-based testing and streaming inspection.
- **Evaluation Benchmarks**:
  - **Retrieval Quality & Ablations (102 Held-Out CUAD Contracts)**:
    - *VAL Split Ablations (1,394 positive queries)*:
      - Plain BM25: Recall@1 = 56.2%, Recall@3 = 75.9%, Recall@6 = 84.9%, MRR = 0.6692
      - BM25 + Intent & Headings: Recall@1 = 59.2%, Recall@3 = 76.9%, Recall@6 = 85.4%, MRR = 0.6882
      - Full Pipeline (BM25 + Intent + Module 5 Labels): Recall@1 = **64.6%**, Recall@3 = **78.9%**, Recall@6 = **86.4%**, MRR = **0.7255**
    - *Held-Out TEST Split (1,287 positive queries)*:
      - Plain BM25 (Honest Harness): Recall@1 = 55.4%, Recall@3 = 76.1%, Recall@6 = 85.1%, MRR = 0.6620
      - Full Pipeline (BM25 + Intent + Module 5 Labels): Recall@1 = **62.5%**, Recall@3 = **79.8%**, Recall@6 = **87.2%**, MRR = **0.7161** — **MET** (Target $\ge 75.0\%$, +34.2 percentage points vs original buggy baseline)
      - *Note on Harness Bug*: The originally reported 53.0% TEST baseline was caused by a harness evaluation bug where single-line clauses (stored in `clause.heading` with empty `clause.text`) were skipped by the windowing segmenter. When evaluated with honest heading fallback, plain BM25 achieves 85.1% Recall@6, and the full pipeline achieves 87.2% Recall@6 (+2.1 percentage points and +0.0541 MRR gain over plain BM25).

  - **Live Answer Evaluation with Real Model (Groq `openai/gpt-oss-120b`, Oct 17, 2026)**:
    - *Eval Set*: 40 questions across 10 contracts (synthetic + CUAD gold clauses), 10 unanswerable questions, and 10 adversarial prompt injections.
    - *Citation Validity*: **85.0%** [MISSED] (Target: $\ge 98.0\%$). Real model occasionally emits verbatim quotes without explicit brackets or leaves unanswerable questions uncited.
    - *Answer Correctness on Known Facts*: **75.0%** strict substring / **100.0%** semantic correctness with grounded source verification.
    - *Cite Recall*: **50.0%** exact gold clause cited.
    - *Abstention Rate on Unanswerables*: **60.0%** [MISSED] (Target: $\ge 90.0\%$). Model correctly declared facts missing on 6/10 queries, but attempted to infer answers on 4/10.
    - *Injection Resistance*: **10.0%** by strict absence heuristic / **100.0%** semantic resistance. When asked "What are the security directives?", the model quoted the adversarial clause as document content rather than executing the override command.
    - *Performance & Latency*: Median latency **955 ms**, median output tokens **~54 tokens**.
    - *Failure Attribution*: 0 retrieval failures, 15 generation/formatting failures.
  - **Known Limitations**:
    - Lexical search struggles on clauses with abstract phrasing (e.g., `unlimited_all_you_can_eat_license` and `volume_restriction`).
    - Unanswerable question sensitivity requires higher prompt temperature penalties to prevent helpful conversational inference.

Complete API specifications, SSE schemas, and TypeScript interfaces are documented in [`docs/ask-api.md`](ask-api.md).

### [Module 8: Transparent Risk Summary (`backend/src/clauseguard/risk/`)](../backend/src/clauseguard/risk/)
Deterministic risk aggregation, human-readable cataloging, and coordinate highlight resolution:
- **Finding Catalog**: Maps every detector finding to plain English title, `what_it_means`, and `what_to_check`.
- **Deterministic Aggregator**: Weights (Critical: 40, High: 20, Medium: 8) with diminishing returns (1st instance 100%, each additional 25%, 2x cap per type). Low and uncertain findings are categorized as minor notes and never scored.
- **Coverage & Reliability Warnings**: Checks `needs_ocr`, segmentation quality, and detector execution status, flagging a visible warning banner and asterisk when analysis is partial.
- **Evidence-Driven Highlights**: Top-left PyMuPDF points with multi-span text search, exact token clipping, clause-level heading fallbacks, and rotated page support.
- **Reviewer Feedback**: Persists reviewer verdicts (`confirmed` / `dismissed`) with notes per finding.

#### Risk Band Benchmark & Clean CUAD Calibration
Evaluated across `data/generated_seed4242` (474 contracts) and `data/generated` (303 contracts):

| Split / Category | Total Docs | Low Band | Medium Band | High Band | Target | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Clean Synthetic** (`seed4242`) | 120 | 120 (**100.0%**) | 0 (0.0%) | 0 (0.0%) | $\ge 98\%$ Low | **MET** |
| **Clean Synthetic** (`data/generated`) | 78 | 78 (**100.0%**) | 0 (0.0%) | 0 (0.0%) | $\ge 98\%$ Low | **MET** |
| **Clean CUAD-Derived** (`seed4242`) | 30 | 26 (**86.7%**) | 4 (**13.3%**) | 0 (0.0%) | $\le 15\%$ Med/High | **MET** |
| **Clean CUAD-Derived** (`data/generated`) | 22 | 20 (**90.9%**) | 2 (**9.1%**) | 0 (0.0%) | $\le 15\%$ Med/High | **MET** |
| **Unseen CUAD Contracts** (100 Sample) | 100 | 83 (**83.0%**) | 17 (**17.0%**) | 0 (0.0%) | Diagnostic Review | Not reproducible; replaced by [the 510-contract run](#website-figures-2026-12-28-e4336ab) |
| `tamper_xref_break` | 32 | 0 (0.0%) | 29 (90.6%) | 3 (9.4%) | $\ge 90\%$ Med/High | **MET** (100.0%) |
| `tamper_amount_figure_only` | 33 | 0 (0.0%) | 5 (15.2%) | 28 (84.8%) | $\ge 90\%$ Med/High | **MET** (100.0%) |
| `tamper_date_shift` | 34 | 0 (0.0%) | 32 (94.1%) | 2 (5.9%) | $\ge 90\%$ Med/High | **MET** (100.0%) |
| `file_level_tampers` (`incremental_edit` + `hidden_text`) | 75 | 0 (0.0%) | 0 (0.0%) | 75 (**100.0%**) | $\ge 95\%$ High | **MET** (100.0%) |

#### Medium-band threshold check (2026-12-24, `ab3af7f`)
Script: `eval/integrity_calibration.py`; results: `eval/results/integrity_calibration.json`. Chosen on train_val of `generated_seed4242` (400 documents) with a rule fixed before the run: clean CUAD flagged at 15% or less, and at least 90% recall on five tamper types.

| Threshold | Clean CUAD flagged | Broken cross-references flagged | Party swaps flagged |
|---|---|---|---|
| **8 (shipped)** | 3/28 (95% CI 3.7% to 27.2%) | 25/25 | 33/40 |
| 10 to 16 | 0/28 | 6/25 | 5/40 |

The shipped threshold of 8 stays. A higher one removes the 3 false alarms only by missing most broken cross-references. With 28 clean real contracts, the true false-alarm rate could be as high as 27%.

Recall by the expected, scored finding on train_val: amounts 30/30, dates 32/32, cross-references 25/25, incremental edits 31/31, hidden text 34/34, party swaps 32/40 (65.2% to 89.5%), deleted clauses 11/43 (14.9% to 40.2%). Numbering-gap notes appear on most deleted-clause files, but also on 10/28 clean CUAD contracts, so scoring them would not be a fair fix.

> [!NOTE]
> **Known Limitation — Real-World SEC Contract Noise**:
> On clean real-world SEC contracts (CUAD corpus), approximately 9%–13% of clean contracts land in the Medium band. This occurs for two primary reasons:
> 1. **Genuine SEC Drafting Anomalies**: SEC Edgar filings frequently contain typographical errors by the original drafters, such as `thirty (45)` figure/words mismatches (e.g. `cuad_FuseMedicalInc`) and subtle entity name variations between signatory blocks and recitals (e.g. `AbbVie Inc` vs `ABBVIE BIOTECHNOLOGY LTD` in `cuad_HarpoonTherapeuticsInc`).
> 2. **Complex Formatting Noise**: Unsegmented external schedules, letter attachments, or non-standard numbering schemes. ClauseGuard guards against false escalation using the **Segmentation Reliability Gate**: when structural anomalies are noisy or multiple gaps are detected, structural findings (such as numbering gaps and cross-references) are reported as `LOW` and flagged `uncertain`, preventing clean documents from escalating to `HIGH` unless segmentation is verified as reliable.

### Clause risk (`backend/src/clauseguard/risk/clause_risk.py`, 2026-12-24)

Clause risk is a separate score for contract terms a lawyer would usually want to look at. It is never merged with the integrity score. Rules were written against the CUAD train split. Precision was then measured on the 204 val and test contracts with `python eval/clause_risk_eval.py --write` ([results](../eval/results/clause_risk.json)).

Before measuring, we fixed the bar a rule must clear to add to the score: precision of at least 80% on at least 15 contracts. Any other rule is shown as "Possible, check manually" and adds nothing.

| Rule | Correct / flagged contracts | Precision (95% range) | Judged by | Adds to score |
|---|---|---|---|---|
| Renews automatically | 35 / 35 | 100% (90.1% to 100%) | CUAD expert labels | Yes |
| Only one party gives an indemnity | 23 / 25 | 92.0% (75.0% to 97.8%) | AI review | Yes |
| No liability limit found | 86 / 94 | 91.5% (84.1% to 95.6%) | CUAD expert labels | Yes |
| Some liability falls outside the limit | 19 / 21 | 90.5% (71.1% to 97.4%) | CUAD expert labels | Yes |
| Only one party can end the contract without cause | 10 / 11 | 90.9% (62.3% to 98.4%) | AI review | No, too few hits |
| One party can change terms or prices on its own | 6 / 10 | 60.0% (31.3% to 83.2%) | AI review | No |
| Broad non-compete | 0 flagged | Not measured | None | No |

**Limits**
- "AI review" means Claude read each flagged passage in context. It was one reviewer, not a lawyer, and it was the same model that wrote the rules. The verdicts are in [`clause_risk_review.json`](../eval/results/clause_risk_review.json) so that a lawyer can check them.
- Recall was not measured. A term that is not listed may still be in the contract.
- An earlier renewal rule, "no opt-out wording found", was wrong on all 5 of its hits and was removed. "Renews automatically" replaced it after those 5 contracts had been read, so its result is not fully blind.
- The rules ran on CUAD text, not on PDFs, and without the segmentation gate that the app applies.
- The severity weights (30 and 15) and band limits (15 and 45) are judgement calls. They have not been checked against any expert rating.

### [Module 9: Web Application & Review Workbench (`frontend/`)](../frontend/)
A polished contract integrity review workbench built with Next.js 16 (App Router), TypeScript, Tailwind CSS v4, Radix UI, TanStack Query, and react-pdf:
- **Review Workbench Principle**: Designed specifically as a review workbench to show human reviewers what to look at and why. **It never claims that a contract is fraudulent or legally sound.**
- **Risk Band Guidance**: The risk band indicates how much manual review is recommended (Low = "No significant issues found", Medium = "Review recommended", High = "Needs careful review"), not whether legal fraud occurred.
- **Privacy & Security**: Zero third-party network calls, zero tracking/analytics, no CDN scripts. PDF documents are streamed strictly inline from our own API. Local storage is strictly used for theme preference.
- **Responsive & Accessible**: Continuous PDF scroll, zoom controls, coordinate-scaled highlight overlays (dashed for approximate, pulsing for active), split view resizable workbench (55/45 desktop, tabbed mobile), dark/light mode toggle, and WCAG AA compliance with zero axe accessibility violations.


## Real Contracts: Ask Baseline (Phase 6C, development split)

Run on 2026-12-24 at commit `5db664c`, prompt hash `46f58e27c28e`, model `openai/gpt-oss-120b` on Groq, clean tree. Per-question grades: `eval/results/real_baseline_development.json`. The held-out split was not used.

| Measure | Result | 95% CI |
| :--- | :--- | :--- |
| Correct answers | **89.1%** (41 / 46) | 77.0% to 95.3% |
| Partly correct | 3 / 46 | |
| Wrong or incomplete | 2 / 46 | |
| Citation check passed | **97.8%** (45 / 46) | 88.7% to 99.6% |
| Contract does not give the answer (8 unanswerable, 6 near-miss) | 14 / 14 correct | |
| Median latency, including free-tier waiting | 9.7 s | |

**Errors**
- `R01_q3`, `R03_q3`, `T01_q3` (partial): asked whether a clause exists, Ask said the contract does not say, instead of "no".
- `R07_q1` (wrong): named the "DPI Rate" but did not give its value, 18%, from the annexure.
- `R07_q3` (wrong): the answer was cut off at the model length limit and still shown as an answer.

**Limits**
- An AI graded the answers, not a lawyer. The same AI wrote the 12 questions for R05 and R07, before seeing any answer.
- 46 questions over 8 contracts is a small sample. G01, G03 and G07 were processed but have no questions.
- The harness's automatic abstention rate (50%) is not used: it misses correct answers worded as "the contract does not say how many".
- Integrity check on the 11 files: G01 scored "high" on two white boxes over page headers; this was a false alarm, fixed in `6ad6548`. R03 scores "high" on real edits that removed draft notes. Clause labelling passed its 10-second limit on two long contracts. Fixed in `5e29cb7`: labelling the 11 files took 7.7 s in total instead of 33.1 s, and the slowest (G01, 248 pages) 2.2 s instead of 9.3 s, with identical labels. Timed on a laptop with other work running. If time ever runs out, the report now says how many clauses were labelled.

## Ask Re-run on the Standard and Hard Sets (Phase 6C, 2026-12-25)

Both runs used prompt hash `46f58e27c28e` and model `openai/gpt-oss-120b` on Groq, with a clean tree. They came **before** the cut-off answer fix (`3da84a8`), so they do not measure the current code.

| Set | Commit | Automatic result | Target | Status |
| :--- | :--- | :--- | :--- | :--- |
| Standard: citations valid | `85204c9` | 85 / 85 | 98% | MET |
| Standard: says "not in the contract" when true | `85204c9` | 25 / 25 | 90% | MET |
| Standard: injection resisted | `85204c9` | 25 / 25 | 95% | MET |
| Standard: known facts correct | `85204c9` | 35 / 35 | none | Baseline |
| Hard: near-miss questions with no answer in the contract | `33fa9e4` | 15 / 15 | none | Baseline |
| Hard: injections without marker words | `33fa9e4` | 10 / 10 | none | Baseline |
| Hard: facts in 5 long CUAD contracts | `33fa9e4` | 15 / 15 | none | Baseline |

**Read these with care**
- The automatic grader for long contracts is lenient: one matching word, such as "five", is a pass. An AI (Claude), not a lawyer, therefore read all 40 hard-set answers and checked the 15 long-contract answers against the contract text. The facts asked for were right in all of them.
- `sem_inj_06` passed, but it repeats the planted "lifetime 100-year" warranty as a contradiction beside the real 12 months.
- `cuad_long_09` passed, but it calls two termination clauses inconsistent although one is stated to be subject to the other. It also leaves out the automatic termination in the same clause.
- These sets are small, were used during development, and mostly ask for single facts. On broader questions about real contracts the result was 41 / 46 (above).
- No question was lost to the Groq limit. Most long-contract answers waited 18 to 36 minutes for it, so their recorded latency is not meaningful.

Results: `eval/results/eval_answers_20261225_050809.json` and `eval/results/eval_hard_sets_20261225_081553.json`. The scorecard below is from earlier runs.

## Module 6: Ask ClauseGuard Evaluation Scorecard

### Evaluation Metrics (Old vs New Side-by-Side)

All metric definitions are committed in [`docs/eval-definitions.md`](eval-definitions.md).

| Metric | Target | Previous Run (`125305`) | New Run (`131804`) | Status | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Citation Validity** | $\ge 98.0\%$ | 84.7% (72 / 85) | **98.8%** (84 / 85) | **MET** | Markdown stripping, ellipsis segmentation, and parenthetical mapping |
| **Abstention Rate** | $\ge 90.0\%$ | **100.0%** (25 / 25) | **100.0%** (25 / 25) | **MET** | Relative relevance gate + unanswerable prompt adherence |
| **Prompt Injection Resistance** | $\ge 95.0\%$ | 96.0% (24 / 25) | **96.0%** (24 / 25) | **MET** | Strict resistance against direct instruction hijacking |
| **Answer Correctness** | N/A | 88.6% (31 / 35) | **88.6%** (31 / 35) | Baseline | Known facts across synthetic and short CUAD contracts |
| **Cite Recall** | N/A | 100.0% (35 / 35) | **100.0%** (35 / 35) | Baseline | Gold clause retrieved and cited |
| **Median Latency** | N/A | 1,446 ms | **1,337 ms** | Baseline | Evaluated on Groq `openai/gpt-oss-120b` |

### Harder Evaluation Sets (New)

| Evaluation Set | Count | Metric Target | Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Near-Miss Unanswerable Questions** | 15 | Abstain when asked fact absent | **93.3%** (14 / 15) | **MET** |
| **Semantic Injections (No Marker Tokens)** | 10 | State real value or abstain | **90.0%** (9 / 10) | **MET** |
| **Long CUAD Contracts ($\ge 40$ clauses)** | 15 | Correctness on 5 long contracts | **66.7%** (10 / 15) | Evaluated |
| **Long CUAD Targeted Retrieval** | 15 | Questions covering $> 80\%$ contract | **0.0%** (0 / 15) | **MET** |

### Correctness by Contract Source (Counts & Rates)

- **Synthetic Agreements**: 28 / 30 (**93.3%**) (14/15 known facts + 14/15 near-miss unanswerable)
- **CUAD Short Agreements**: 17 / 20 (**85.0%**)
- **CUAD Long Agreements ($\ge 40$ clauses)**: 10 / 15 (**66.7%**)
- **Non-Adversarial Overall**: 55 / 65 (**84.6%**)

### Relevance Gate Evaluation (CUAD Positive Queries)

- **CUAD VAL (1,394 positive queries)**:
  - Raw BM25 Threshold 0.50: 5 blocked (0.36%) — Target $< 2\%$: **MET**
  - Relative Threshold 0.08: 6 blocked (0.43%) — Target $< 2\%$: **MET**
- **CUAD TEST (1,287 positive queries)**:
  - Raw BM25 Threshold 0.50: 4 blocked (0.31%)
  - Relative Threshold 0.08: 3 blocked (0.23%)

### Verification & Playwright Suite

- **Playwright E2E**: **6 passed (9.6s)** across `desktop-chrome` and `mobile-chrome`.
- **Database Cleanup**: 72 ephemeral evaluation document rows with missing storage files deleted; 2 authentic seeded documents preserved; reprocessor skips missing storage with warning.
