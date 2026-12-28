/**
 * Blog posts. Every number is a measured result; the ones taken from evaluation files are
 * compared with them by `tests/site-pages.test.tsx`.
 */

export type FigureId = "finding-types" | "hidden-text" | "before-after";

export type Block =
  | { kind: "p"; text: string }
  | { kind: "h"; text: string }
  | { kind: "list"; items: string[] }
  | { kind: "figure"; id: FigureId };

export interface Post {
  slug: string;
  title: string;
  summary: string;
  /** ISO date of publication. */
  date: string;
  topic: string;
  blocks: Block[];
}

/** Public contracts with each scored finding, from cuad_band_20261228.json. */
export const FLAGGED_BY_TYPE = [
  { id: "dangling_reference", label: "Points to a clause that is not there", hits: 39, total: 510 },
  { id: "figure_words_mismatch", label: "Words and figures differ", hits: 14, total: 510 },
  { id: "duplicate_clause_number", label: "Two clauses share a number", hits: 7, total: 510 },
  { id: "party_name_variant", label: "Party name written two ways", hits: 3, total: 510 },
  { id: "date_order_conflict", label: "Dates in the wrong order", hits: 3, total: 510 },
  { id: "numbering_gap", label: "A clause number is missing", hits: 1, total: 510 },
];

export const POSTS: Post[] = [
  {
    slug: "510-public-contracts",
    title: "We checked 510 public contracts. 62 were flagged.",
    summary: "What goes wrong in real contracts, and how sure we are about it.",
    date: "2026-12-28",
    topic: "Results",
    blocks: [
      {
        kind: "p",
        text: "CUAD is a public collection of 510 commercial contracts, put together for research. We ran Aeqi on all of them. We did not pick a sample, and we did not change the files.",
      },
      {
        kind: "p",
        text: "Aeqi flagged 62 of them for review. 59 scored medium and 3 scored high. The other 448 scored low.",
      },
      { kind: "h", text: "The most common problem is a broken reference" },
      {
        kind: "p",
        text: "In 39 contracts, a clause points to another clause that Aeqi could not find. Amounts that differ in words and figures came second, in 14 contracts.",
      },
      { kind: "figure", id: "finding-types" },
      { kind: "h", text: "Some of these are real mistakes" },
      {
        kind: "p",
        text: "One contract says “thirty (45) days”. Another says “thirty (60) days”. Someone changed the number and forgot the word, or the other way round. If a payment is late, both sides can point to the same line and disagree.",
      },
      { kind: "h", text: "Some are probably not" },
      {
        kind: "p",
        text: "We have not read all 62, so we do not know how many flags are wrong. A reference can also look broken because a schedule was left out of the file.",
      },
      { kind: "h", text: "What this does not show" },
      {
        kind: "list",
        items: [
          "CUAD is plain text, so only the wording was checked. The PDF checks did not run.",
          "Parts of CUAD were used while the rules were written, so this is not a blind test.",
          "A low score means that nothing was found. It does not mean that a contract is fair.",
        ],
      },
    ],
  },
  {
    slug: "text-you-cannot-see",
    title: "A PDF can hold text you cannot see",
    summary: "Nine ways to change a contract file, and the two that still get past us sometimes.",
    date: "2026-12-28",
    topic: "How it works",
    blocks: [
      {
        kind: "p",
        text: "When you read a PDF, you see what was drawn on the page. The file can hold more than that. White letters on white paper are still in the file. So is a sentence in type too small to read, or a line hidden under a white box.",
      },
      {
        kind: "p",
        text: "That matters because software reads the file, not the page. Search, copy and paste, and AI tools can all pick up words that you never saw.",
      },
      { kind: "figure", id: "hidden-text" },
      { kind: "h", text: "How we tested it" },
      {
        kind: "p",
        text: "We took 11 real public contracts and altered each one in nine ways, with tools other than our own. That gave us 99 files. Aeqi caught 94.",
      },
      {
        kind: "list",
        items: [
          "Caught in all 11 contracts: white text, almost white text, tiny text, text off the page, text under a white box, text at zero opacity, and a later edit.",
          "Clipped text, which is cut off by an invisible frame: 10 of 11.",
          "Text set to be invisible: 7 of 11.",
        ],
      },
      { kind: "h", text: "Why we miss some" },
      {
        kind: "p",
        text: "A scanned contract is a picture. Scanning software often adds an invisible layer of text on top, so that you can search it. Hidden text on a scanned page looks the same as that layer. If we reported it, we would raise an alarm on ordinary scans.",
      },
      {
        kind: "p",
        text: "We improved the checks using these same 11 contracts, so expect somewhat lower results on files we have never seen.",
      },
    ],
  },
  {
    slug: "why-the-100-percent-is-gone",
    title: "Why we took 100% off our home page",
    summary: "A perfect score on your own test says little. Here is what we show now.",
    date: "2026-12-28",
    topic: "How we work",
    blocks: [
      {
        kind: "p",
        text: "Our home page used to show 100% in large type. The number was real. Our PDF checks had found every hidden text and later edit in our test files.",
      },
      {
        kind: "p",
        text: "The problem was the test. We had made those files with our own generator, and we had built the checks with the same files in front of us. A perfect score partly showed that we knew our own tricks.",
      },
      { kind: "h", text: "A harder test" },
      {
        kind: "p",
        text: "So we altered nine real contracts with other tools. Seven of the nine kinds of change were caught every time. The other two were not. Text cut off by a clipping frame was missed in all nine contracts, and invisible text was caught in only five.",
      },
      { kind: "figure", id: "before-after" },
      {
        kind: "p",
        text: "We fixed most of the first problem. The second has a limit that we explain on the benchmarks page.",
      },
      { kind: "h", text: "One number had no source" },
      {
        kind: "p",
        text: "We also claimed that 83 of 100 unseen contracts scored low. When we went to update it, we found no script and no results file behind it. We removed it and ran all 510 contracts instead.",
      },
      { kind: "h", text: "What we do now" },
      {
        kind: "list",
        items: [
          "Every figure on our benchmarks page comes from a saved results file. An automatic test fails if the two differ.",
          "The weakest result is shown next to the best one. Today that is deleted clauses: 13 of 52 found.",
          "Each chart says how the test could flatter us.",
        ],
      },
    ],
  },
];

export function getPost(slug: string): Post | undefined {
  return POSTS.find((post) => post.slug === slug);
}

/** Whole minutes at 200 words a minute, never less than one. */
export function readingMinutes(post: Post): number {
  const words = post.blocks
    .flatMap((block) => (block.kind === "list" ? block.items : block.kind === "figure" ? [] : [block.text]))
    .join(" ")
    .split(/\s+/).length;
  return Math.max(1, Math.round(words / 200));
}

export function formatDate(iso: string): string {
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}
