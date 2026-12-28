/**
 * Band limits from `config.py` and `risk/clause_risk.py`, checked by `tests/site-pages.test.tsx`.
 * An integrity result is also high with any critical finding, or any high finding about the
 * file itself, whatever the score (`risk/aggregate.py`).
 */
export const SCORE_BANDS = {
  integrity: {
    name: "Integrity score",
    medium: 8,
    high: 60,
    exception: "One critical finding, or one serious sign that the file was changed, also makes the result high.",
  },
  clauseRisk: { name: "Clause risk score", medium: 15, high: 45, exception: "" },
} as const;
