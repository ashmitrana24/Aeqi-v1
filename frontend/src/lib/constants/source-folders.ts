/** Folders shown on the Source code page. `tests/site-pages.test.tsx` checks that each one exists. */
export const SOURCE_FOLDERS = [
  {
    name: "parsing",
    path: "backend/src/clauseguard/parsing",
    title: "Reads the contract",
    text: "Takes the text out of a PDF or Word file and splits it into numbered clauses.",
  },
  {
    name: "forensics",
    path: "backend/src/clauseguard/forensics",
    title: "Checks the file",
    text: "Looks for hidden text, later edits, broken digital signatures, scripts and covered areas.",
  },
  {
    name: "consistency",
    path: "backend/src/clauseguard/consistency",
    title: "Checks the wording",
    text: "Compares amounts, dates, party names, clause numbers and references with each other.",
  },
  {
    name: "clauses",
    path: "backend/src/clauseguard/clauses",
    title: "Labels the clauses",
    text: "Gives each clause a topic and picks out key terms, such as notice periods and governing law.",
  },
  {
    name: "risk",
    path: "backend/src/clauseguard/risk",
    title: "Works out the two scores",
    text: "Fixed rules turn findings into the integrity score and the clause risk score. No chatbot is involved.",
  },
  {
    name: "compare",
    path: "backend/src/clauseguard/compare",
    title: "Compares two versions",
    text: "Lines up the clauses of two contracts and reports what changed between them.",
  },
  {
    name: "eval",
    path: "eval",
    title: "Measures all of it",
    text: "The scripts behind every figure on this website, with their saved results.",
  },
  {
    name: "frontend",
    path: "frontend",
    title: "The website and the app",
    text: "This page is in here too.",
  },
];
