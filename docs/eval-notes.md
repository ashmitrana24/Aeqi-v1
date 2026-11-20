# Evaluation Notes & Gold Limitations

## 1. Known Gold Limitation: `cuad_long_05` (WhiteSmoke Agreement Term)

In the Long-CUAD harder evaluation set, record `cuad_long_05` asks:
> *"What is the term of the WhiteSmoke agreement?"* (`WHITESMOKE,INC_11_08_2011-EX-10.26-PROMOTION AND DISTRIBUTION AGREEMENT`)

- **Gold Expectation vs Ground Truth**: The evaluation benchmark gold label expects a specific term duration. However, in the filed contract excerpt present in the CUAD dataset, the operative term length clause is omitted/redacted from the excerpt text.
- **Model Behavior**: The model evaluates the available text, identifies that the term length is absent from the excerpts, and responds honestly that the contract does not state a duration.
- **Policy**: `cuad_long_05` is intentionally maintained as a documented failing record (14/15 correct, 93.3%) rather than modifying the benchmark gold standard or altering model behavior with artificial overrides.
- **Correction**: Earlier notes that attributed discrepancies in long-CUAD to `cuad_long_12` or pre-`6e1af49` heading segmentation were incorrect; `cuad_long_12` (Intricon governing law, Victoria, Australia) passes cleanly, and the single ungrounded answer in long-CUAD is exclusively `cuad_long_05` due to this excerpt truncation.

---

## 2. Note on Earlier "Temporary Subset" in Previous Run

During earlier development benchmarks, a temporary development slice containing alternate question prompts (such as early agreement-date formulations) was run for rapid local debugging before the canonical 15-question long-CUAD evaluation suite was standardized and executed against the live API.

---

## 3. Module 7: Version Comparison Benchmark (`eval_compare.py`)

- **Synthetic Edit Benchmark (100 CUAD Test Contracts)**:
  - Total ground truth material changes: 891
  - Detected ground truth material changes: 818
  - Material change recall: 91.81% (0.9181)
  - False positive rate: 2.85% (0.0285)
  - Alignment accuracy: 100.00% (1.0000)
  - Largest contract (408 clauses) runtime: p50 = 121.84 ms, p95 = 127.14 ms
- **Formatting-Only Negatives (100 CUAD Test Contracts)**:
  - Evaluated with whitespace, line breaks, soft/line-break hyphens, smart/curly quotes, and non-breaking spaces (U+00A0, U+202F, U+2011).
  - Reported changes: exactly 0 across all 100 contracts (100% passed).
- **Fixture Verification**:
  - `clean vs clean_v2`: EXACTLY 6 material changes detected with zero false positives.
  - `errors vs clean`: Correctly detects added clause 18 (Stamp Duty), clause 8 retitled/rewritten (non-compete removed), and all changes in clauses 2, 3, 4, 5, 9, 10, 11, 12, 14, 15. Full change list recorded in `eval/results/compare_results.json`.

