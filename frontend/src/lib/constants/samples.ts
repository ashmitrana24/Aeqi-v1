/**
 * Sample contracts offered on the Samples page. Score, band, counts and findings are
 * compared with `eval/results/sample_findings.json` by `tests/site-pages.test.tsx`.
 */

export interface SampleFinding {
  type: string;
  severity: "critical" | "high" | "medium" | "low";
  title: string;
  detail: string;
}

/** A piece of the contract. `finding` is an index into the sample's findings. */
export interface SheetPart {
  text: string;
  finding?: number;
}

export interface SheetLine {
  heading?: string;
  parts: SheetPart[];
  /** In the file, but too small or faint to be read on the page. */
  hidden?: boolean;
}

export interface Sample {
  file: string;
  name: string;
  hint: string;
  title: string;
  pages: number;
  clauses: number;
  score: number;
  band: "low" | "medium" | "high";
  sheet: SheetLine[];
  findings: SampleFinding[];
}

export const SAMPLES: Sample[] = [
  {
    file: "amount_and_date_discrepancy.pdf",
    name: "Numbers that clash",
    hint: "An amount and two dates",
    title: "Non-disclosure and confidentiality agreement",
    pages: 3,
    clauses: 16,
    score: 65,
    band: "high",
    sheet: [
      {
        parts: [
          { text: "Effective Date: " },
          { text: "2024-09-26", finding: 1 },
          { text: "  Termination Date: " },
          { text: "2023-04-22", finding: 1 },
        ],
      },
      {
        heading: "7. Term",
        parts: [
          { text: "This Agreement shall commence on the Effective Date, " },
          { text: "2024-09-26, and shall continue until 2023-04-22", finding: 2 },
          { text: ", unless earlier terminated in accordance with Clause 6." },
        ],
      },
      {
        heading: "10. Payment Terms",
        parts: [
          { text: "Pinnacle Innovations Corp. shall pay Meridian Services LLP a fee of " },
          { text: "Rs. 43,00,000 (Rupees Four lakh Only)", finding: 0 },
          { text: " for the Services rendered under this Agreement." },
        ],
      },
    ],
    findings: [
      {
        type: "figure_words_mismatch",
        severity: "critical",
        title: "Amount in words doesn't match the figure",
        detail: "The figure is 4,300,000. The words say 400,000.",
      },
      {
        type: "date_order_conflict",
        severity: "high",
        title: "Conflicting date sequence",
        detail: "On page 1, the contract ends 17 months before it starts.",
      },
      {
        type: "date_order_conflict",
        severity: "high",
        title: "Conflicting date sequence",
        detail: "Clause 7 repeats the same two dates.",
      },
      {
        type: "metadata_anomaly",
        severity: "low",
        title: "Conflicting or suspicious document metadata",
        detail: "The file says it was changed a year after it was made. Usually harmless alone.",
      },
    ],
  },
  {
    file: "post_creation_edited_contract.pdf",
    name: "Edited after it was made",
    hint: "A changed date and hidden text",
    title: "Employment agreement",
    pages: 3,
    clauses: 17,
    score: 68,
    band: "high",
    sheet: [
      {
        parts: [
          { text: "Effective Date: " },
          { text: "2025-02-07", finding: 0 },
          { text: "  Termination Date: 2025-02-07" },
        ],
      },
      {
        heading: "2. Term",
        parts: [
          {
            text: "This Agreement shall commence on the Effective Date, 2024-02-07, and shall continue until 2025-02-07.",
          },
        ],
      },
      {
        heading: "15. Entire Agreement",
        parts: [
          {
            text: "This Agreement, together with all Schedules and Exhibits attached hereto, constitutes the entire agreement between the Parties.",
          },
        ],
      },
      {
        hidden: true,
        parts: [
          { text: "HIDDEN " },
          { text: "CLAUSE D", finding: 2 },
          { text: ": " },
          {
            text: "The Service Provider shall not be liable for any damages exceeding one hundred rupees (Rs. 100) regardless of the nature of the claim.",
            finding: 1,
          },
        ],
      },
    ],
    findings: [
      {
        type: "incremental_update",
        severity: "critical",
        title: "Post-creation revision or alteration",
        detail: "Page 1 said 2024-02-07 in the first version of the file. It now says 2025-02-07.",
      },
      {
        type: "hidden_text",
        severity: "high",
        title: "Hidden or invisible text detected",
        detail: "Page 2 holds a sentence in half-point type, far too small to read.",
      },
      {
        type: "dangling_reference",
        severity: "medium",
        title: "Cross-reference to non-existent clause",
        detail: "The hidden text calls itself Clause D. The contract has no Clause D.",
      },
    ],
  },
  {
    file: "clean_consulting_agreement.pdf",
    name: "Nothing to report",
    hint: "The employment contract, not altered",
    title: "Employment agreement",
    pages: 3,
    clauses: 17,
    score: 0,
    band: "low",
    sheet: [
      { parts: [{ text: "Effective Date: 2024-02-07  Termination Date: 2025-02-07" }] },
      {
        heading: "2. Term",
        parts: [
          {
            text: "This Agreement shall commence on the Effective Date, 2024-02-07, and shall continue until 2025-02-07.",
          },
        ],
      },
      {
        heading: "4. Non-Solicitation",
        parts: [
          {
            text: "During the term of this Agreement and for a period of twelve (12) months after its termination, neither Party shall directly or indirectly solicit or recruit any employee or contractor of the other Party who was involved in the performance of this Agreement.",
          },
        ],
      },
    ],
    findings: [],
  },
];
