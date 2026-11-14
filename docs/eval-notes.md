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
