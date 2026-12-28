/**
 * Every figure in the landing page benchmark section.
 *
 * Counts are copied from the saved evaluation files named in `source`, and
 * `tests/benchmarks.test.tsx` fails if they differ. Percentages are always
 * calculated from the counts, never typed.
 */

export interface BenchmarkResult {
  /** Key of the measurement in the source file. */
  id: string;
  label: string;
  hits: number;
  total: number;
}

export interface BenchmarkView {
  id: "planted" | "altered" | "false-alarms";
  tag: string;
  headline: string;
  subtitle: string;
  summary: string;
  facts: { label: string; value: string }[];
  caution: string;
  chartTitle: string;
  /** True when a tall bar is a bad result. */
  lowerIsBetter: boolean;
  /** Top of the percentage axis. The axis always starts at zero. */
  axisMax: number;
  source: string;
  results: BenchmarkResult[];
}

/** Results at or above this share are drawn in the dark tone. */
export const STRONG_RESULT_PERCENT = 90;

export function percent({ hits, total }: Pick<BenchmarkResult, "hits" | "total">): number {
  return (hits / total) * 100;
}

/** "100%", "0%" or one decimal, such as "83.0%". Never rounds up to 100% or down to 0%. */
export function formatPercent(result: Pick<BenchmarkResult, "hits" | "total">): string {
  if (result.hits === 0) return "0%";
  if (result.hits === result.total) return "100%";
  return `${Math.min(99.9, Math.max(0.1, percent(result))).toFixed(1)}%`;
}

function sumOf(results: BenchmarkResult[]): string {
  const add = (key: "hits" | "total") => results.reduce((sum, r) => sum + r[key], 0);
  return `${add("hits")} of ${add("total")}`;
}

const PLANTED: BenchmarkResult[] = [
  { id: "amount_figure_only", label: "Amounts", hits: 33, total: 33 },
  { id: "date_shift", label: "Dates", hits: 34, total: 34 },
  { id: "xref_break", label: "Cross-references", hits: 32, total: 32 },
  { id: "incremental_edit", label: "Later edits", hits: 35, total: 35 },
  { id: "hidden_text", label: "Hidden text", hits: 41, total: 41 },
  { id: "party_swap", label: "Party swaps", hits: 39, total: 47 },
  { id: "clause_delete", label: "Deleted clauses", hits: 13, total: 52 },
];

const ALTERED: BenchmarkResult[] = [
  { id: "white_text", label: "White text", hits: 11, total: 11 },
  { id: "near_white_text", label: "Almost white", hits: 11, total: 11 },
  { id: "one_point_text", label: "Tiny text", hits: 11, total: 11 },
  { id: "off_page_text", label: "Off the page", hits: 11, total: 11 },
  { id: "covered_by_white_box", label: "Under a box", hits: 11, total: 11 },
  { id: "zero_opacity_text", label: "Zero opacity", hits: 11, total: 11 },
  { id: "incremental_visible_edit", label: "Later edit", hits: 11, total: 11 },
  { id: "clipped_away_text", label: "Clipped text", hits: 10, total: 11 },
  { id: "invisible_render_mode", label: "Invisible text", hits: 7, total: 11 },
];

const FALSE_ALARMS: BenchmarkResult[] = [
  { id: "clean_synthetic", label: "Generated PDFs", hits: 0, total: 120 },
  { id: "clean_cuad", label: "PDFs with real wording", hits: 3, total: 30 },
  { id: "benign_original", label: "Real PDFs", hits: 1, total: 11 },
  { id: "cuad_all", label: "All CUAD contracts", hits: 62, total: 510 },
];

export const BENCHMARK_VIEWS: BenchmarkView[] = [
  {
    id: "planted",
    tag: "PLANTED CHANGES",
    headline: sumOf(PLANTED),
    subtitle: "FOUND IN GENERATED CONTRACTS",
    summary:
      "We generated contracts and planted changes in them. For seven kinds of change, this is how often Aeqi raised the right finding.",
    facts: [
      { label: "Files tested", value: "474 PDFs, 150 left clean" },
      { label: "Made from", value: "Our own templates and public CUAD contracts" },
      { label: "Measured", value: "28 Dec 2026, commit e4336ab" },
      { label: "Weakest result", value: "Deleted clauses, 13 of 52" },
    ],
    caution:
      "Most of these files were used while building the checks. We also planted new clauses, and amounts changed in both words and figures. They are not counted here, because the checks are not built to find them.",
    chartTitle: "Share of planted changes found",
    lowerIsBetter: false,
    axisMax: 100,
    source: "integrity_calibration_20261228.json",
    results: PLANTED,
  },
  {
    id: "altered",
    tag: "REAL CONTRACTS, ALTERED",
    headline: sumOf(ALTERED),
    subtitle: "CHANGES MADE WITH OUTSIDE TOOLS FOUND",
    summary:
      "We took 11 real public contracts and altered each one in nine ways, using tools other than our own generator.",
    facts: [
      { label: "Files tested", value: "99 altered PDFs" },
      { label: "Made from", value: "11 real public contracts" },
      { label: "Measured", value: "28 Dec 2026, commit e4336ab" },
      { label: "Weakest result", value: "Invisible text, 7 of 11" },
    ],
    caution:
      "The checks were improved using these same 11 contracts. Invisible text on a scanned page looks like a normal scan layer, so it is not reported.",
    chartTitle: "Share of altered files caught",
    lowerIsBetter: false,
    axisMax: 100,
    source: "independent_tamper_20261228.json",
    results: ALTERED,
  },
  {
    id: "false-alarms",
    tag: "FALSE ALARMS",
    headline: "62 of 510",
    subtitle: "PUBLIC CONTRACTS FLAGGED, LOWER IS BETTER",
    summary:
      "We ran contracts we had not altered, including all 510 in the public CUAD set, and counted how many were still flagged for review.",
    facts: [
      { label: "Files tested", value: "161 PDFs and 510 text files" },
      { label: "Made from", value: "Our templates, CUAD and 11 real contracts" },
      { label: "Measured", value: "28 Dec 2026, commit e4336ab" },
      { label: "Weakest result", value: "All CUAD contracts, 62 of 510" },
    ],
    caution:
      "Of the 62, 59 scored medium and 3 scored high. Some contain real drafting mistakes, so not every flag is wrong. CUAD is plain text, so only the wording was checked.",
    chartTitle: "Share of unaltered contracts flagged",
    lowerIsBetter: true,
    axisMax: 20,
    source: "integrity_calibration_20261228.json, independent_tamper_20261228.json, cuad_band_20261228.json",
    results: FALSE_ALARMS,
  },
];
