import type { BarRow } from "@/components/site/ResultBars";

/**
 * Results on the Benchmarks page that are not on the landing page. Counts are copied from
 * the files in `source` and compared with them by `tests/site-pages.test.tsx`.
 */

export interface ResultSet {
  id: "terms" | "compare" | "labels";
  name: string;
  headline: string;
  measures: string;
  summary: string;
  caution: string;
  measured: string;
  source: string;
  rows: BarRow[];
}

export const RESULT_SETS: ResultSet[] = [
  {
    id: "terms",
    name: "Risky terms",
    headline: "Six rules, measured one by one",
    measures: "Share of flags that were right",
    summary:
      "We ran the clause risk rules on 204 public contracts that were not used to write them, then checked every contract they flagged.",
    caution:
      "This shows how often a flag is right. It does not show how many risky terms were missed, which we have not measured. Three of the six were judged by an AI reviewer, not a lawyer. A seventh rule, broad non-compete, flagged nothing.",
    measured: "24 Dec 2026",
    source: "clause_risk.json",
    rows: [
      { id: "auto_renewal", label: "Renews automatically", hits: 35, total: 35, note: "Rewritten after we had read five of these contracts." },
      { id: "one_sided_indemnity", label: "Only one party gives an indemnity", hits: 23, total: 25, note: "Judged by an AI reviewer." },
      { id: "no_liability_cap", label: "No liability limit found", hits: 86, total: 94 },
      { id: "one_sided_termination", label: "Only one party can end the contract without cause", hits: 10, total: 11, note: "Judged by an AI reviewer. Too few contracts, so it adds nothing to the score." },
      { id: "liability_outside_cap", label: "Some liability falls outside the limit", hits: 19, total: 21 },
      { id: "unilateral_amendment", label: "One party can change terms or prices on its own", hits: 6, total: 10, note: "Judged by an AI reviewer. Not reliable enough, so it adds nothing to the score." },
    ],
  },
  {
    id: "compare",
    name: "Comparing versions",
    headline: "1151 of 1291 planted changes found",
    measures: "Share of planted changes found",
    summary:
      "We made 13 kinds of change in 100 public contracts, compared each one with its original, and counted how many Aeqi reported.",
    caution:
      "Aeqi reported 1835 changes in total, and 214 of them matched nothing we had changed. The way contracts are read has been updated since this run, so the figures may have moved.",
    measured: "29 Nov 2026, commit 4203379",
    source: "compare_results_latest.json",
    rows: [
      { id: "clause_added", label: "Clause added", hits: 100, total: 100 },
      { id: "heavy_rewrite", label: "Clause rewritten", hits: 100, total: 100 },
      { id: "top_clause_renumber", label: "Clause renumbered", hits: 99, total: 100 },
      { id: "clause_removed", label: "Clause removed", hits: 89, total: 91 },
      { id: "amount_in_words", label: "Amount in words", hits: 91, total: 100 },
      { id: "place_name_change", label: "Place name", hits: 90, total: 100 },
      { id: "subject_swap", label: "Who must act", hits: 86, total: 100 },
      { id: "duration", label: "Length of time", hits: 85, total: 100 },
      { id: "amount_figure", label: "Amount in figures", hits: 84, total: 100 },
      { id: "qualifier_deletion", label: "Qualifying words removed", hits: 83, total: 100 },
      { id: "percentage", label: "Percentage", hits: 82, total: 100 },
      { id: "definition_change", label: "Definition", hits: 82, total: 100 },
      { id: "modal_flip", label: "“Shall” and “may” swapped", hits: 80, total: 100 },
    ],
  },
  {
    id: "labels",
    name: "Clause labels",
    headline: "725 of 1091 labels right",
    measures: "Share of labels that were right",
    summary:
      "Aeqi labels each clause by topic. We compared its labels with those of legal experts on 102 public contracts it had not seen.",
    caution:
      "This is the weakest part of Aeqi, so treat a label as a hint. It also missed 419 of the 1144 labels the experts gave. The chart shows topics with at least 40 examples; rarer topics do worse. The run has not been repeated since October.",
    measured: "17 Oct 2026",
    source: "final_honest_evaluation.json",
    rows: [
      { id: "cap_on_liability", label: "Liability limit", hits: 53, total: 55 },
      { id: "governing_law", label: "Governing law", hits: 83, total: 92 },
      { id: "anti_assignment", label: "No transfer without consent", hits: 71, total: 82 },
      { id: "audit_rights", label: "Audit rights", hits: 56, total: 65 },
      { id: "license_grant", label: "Licence granted", hits: 66, total: 80 },
      { id: "non_transferable_license", label: "Licence cannot be transferred", hits: 26, total: 35 },
      { id: "insurance", label: "Insurance", hits: 34, total: 46 },
      { id: "post_termination_services", label: "Duties after the end", hits: 22, total: 33 },
      { id: "exclusivity", label: "Exclusivity", hits: 29, total: 48 },
      { id: "termination_for_convenience", label: "Ending without a reason", hits: 32, total: 57 },
      { id: "minimum_commitment", label: "Minimum commitment", hits: 44, total: 84 },
      { id: "revenue_profit_sharing", label: "Revenue sharing", hits: 31, total: 76 },
    ],
  },
];
