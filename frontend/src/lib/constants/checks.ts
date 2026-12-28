/**
 * Every check listed on the Checks page.
 *
 * Ids and titles must match the engine (`risk/catalog.py` and `risk/clause_risk.py`);
 * `tests/site-pages.test.tsx` fails if they differ. The examples are made up.
 */

export type CheckGroupId = "file" | "wording" | "terms";

export interface Check {
  id: string;
  title: string;
  meaning: string;
  look: string;
  /** Example with the part that raises the check in the middle. */
  example: [before: string, marked: string, after: string];
  /** Shown when the check has a limit the reader should know. */
  limit?: string;
}

export interface CheckGroup {
  id: CheckGroupId;
  name: string;
  summary: string;
  /** Which of the two scores these checks can raise. */
  score: string;
  checks: Check[];
}

export const CHECK_GROUPS: CheckGroup[] = [
  {
    id: "file",
    name: "The file",
    summary: "Was the document changed, or is something in it hidden?",
    score: "Integrity score",
    checks: [
      {
        id: "hidden_text",
        title: "Hidden or invisible text detected",
        meaning: "The file holds text that a reader cannot see: white, tiny, covered, clipped or off the page.",
        look: "Read the hidden words and ask why they are there.",
        example: ["Fees are fixed for the term. ", "The Supplier may raise its fees at any time.", ""],
        limit: "Invisible text on top of a scanned page looks like a normal scan layer, so it is not reported.",
      },
      {
        id: "incremental_update",
        title: "Post-creation revision or alteration",
        meaning: "The PDF was saved again after it was made, and the page content changed.",
        look: "Compare the old and new wording and check that both sides agreed to it.",
        example: ["Effective Date: ", "2024-02-07 became 2025-02-07", ""],
      },
      {
        id: "signature_invalid",
        title: "Digital signature integrity issue",
        meaning: "A digital signature no longer matches the content it was applied to.",
        look: "Ask the signer for the original file and compare the two.",
        example: ["Signature on page 4: ", "content does not match what was signed", ""],
        limit: "Aeqi does not confirm who signed. It checks digital signatures, not handwriting.",
      },
      {
        id: "post_signature_modification",
        title: "Document modified after signature",
        meaning: "Something was added or changed after a digital signature was applied.",
        look: "Find out what was added after signing and who added it.",
        example: ["Signed on 3 March. ", "Page 2 changed on 9 March", "."],
      },
      {
        id: "annotation_overlay",
        title: "Suspicious visual overlay or annotation",
        meaning: "A box or annotation covers part of the page.",
        look: "Check what is underneath and whether it was meant to be covered.",
        example: ["The total fee is ", "[covered by a white box]", "."],
      },
      {
        id: "active_content",
        title: "Active content or executable script found",
        meaning: "The PDF contains a script or an action that can run when it is opened.",
        look: "A contract rarely needs one. Ask for a plain copy.",
        example: ["When the file opens: ", "run script", ""],
      },
      {
        id: "metadata_anomaly",
        title: "Conflicting or suspicious document metadata",
        meaning: "The dates or software names stored in the file do not fit together.",
        look: "Usually harmless alone. Weigh it with the other findings.",
        example: ["Created 1 January 2024, ", "changed 31 December 2024", ""],
      },
      {
        id: "tracked_changes",
        title: "Unaccepted tracked changes",
        meaning: "A Word file still has edits that nobody has accepted or rejected.",
        look: "Settle each change in Word before anyone signs.",
        example: ["Payment within ", "30 days, changed to 60 days", "."],
      },
      {
        id: "word_comments",
        title: "Review comments in the Word file",
        meaning: "A Word file still has margin comments. They are not contract terms and are not analysed.",
        look: "Read them and make sure each open point is settled.",
        example: ["Clause 8, comment: ", "“Are we happy with this?”", ""],
        limit: "Shown as a minor note. It adds nothing to the score.",
      },
    ],
  },
  {
    id: "wording",
    name: "The wording",
    summary: "Does the contract contradict itself?",
    score: "Integrity score",
    checks: [
      {
        id: "figure_words_mismatch",
        title: "Amount in words doesn't match the figure",
        meaning: "The same amount is written in figures and in words, and the two are different.",
        look: "Agree which amount is right, then correct the other.",
        example: ["pay within ", "thirty (45) days", " of the invoice"],
      },
      {
        id: "percentage_amount_mismatch",
        title: "Percentage of amount calculation mismatch",
        meaning: "A percentage of an amount does not give the result the contract states.",
        look: "Redo the sum and correct the wrong number.",
        example: ["a deposit of ", "20% of $50,000, being $15,000", ""],
      },
      {
        id: "date_order_conflict",
        title: "Conflicting date sequence",
        meaning: "Something ends before it begins.",
        look: "Check the start and end dates against what was agreed.",
        example: ["starts on ", "1 March 2027 and ends on 28 February 2026", ""],
      },
      {
        id: "effective_date_conflict",
        title: "Multiple or conflicting effective dates",
        meaning: "The contract gives more than one start date.",
        look: "Decide which date counts and use it everywhere.",
        example: ["Effective 1 May 2027 … ", "effective from 15 May 2027", ""],
      },
      {
        id: "term_length_conflict",
        title: "Stated term contradicts date span",
        meaning: "The stated length does not fit the start and end dates.",
        look: "Decide whether the length or the end date is right.",
        example: ["a term of ", "two years, from 1 June 2027 to 31 May 2028", ""],
      },
      {
        id: "party_name_variant",
        title: "Inconsistent party name or spelling",
        meaning: "A party's name is written in more than one way.",
        look: "Check the exact legal name in the company register.",
        example: ["Harbour Foods Ltd … ", "Harbor Foods Limited", " shall pay"],
      },
      {
        id: "unknown_party_entity",
        title: "Unidentified contracting entity",
        meaning: "A clause names a company that was never introduced as a party.",
        look: "It may be a leftover from another contract.",
        example: ["", "Eastgate Holdings Ltd", " shall provide the Services"],
        limit: "Shown as a minor note. It adds nothing to the score.",
      },
      {
        id: "dangling_reference",
        title: "Cross-reference to non-existent clause",
        meaning: "A clause points to another clause that is not in the contract.",
        look: "Find the clause that was meant, or ask what was removed.",
        example: ["limited to the amount in ", "Section 9.2", ", in a contract that ends at 8"],
      },
      {
        id: "duplicate_clause_number",
        title: "Duplicate clause numbering",
        meaning: "Two clauses have the same number, so a reference to it is unclear.",
        look: "Renumber them and update the references.",
        example: ["6. Confidentiality … ", "6. Termination", ""],
      },
      {
        id: "numbering_gap",
        title: "Missing or skipped clause number",
        meaning: "A clause number is missing, which can mean that a clause was removed.",
        look: "Ask whether a clause was taken out on purpose.",
        example: ["7. Warranties … ", "9. Liability", ""],
        limit: "In our tests Aeqi noticed only 13 of 52 deleted clauses.",
      },
    ],
  },
  {
    id: "terms",
    name: "The terms",
    summary: "Which terms usually deserve a closer look?",
    score: "Clause risk score",
    checks: [
      {
        id: "no_liability_cap",
        title: "No liability limit found",
        meaning: "No clause limits what a party may have to pay if something goes wrong.",
        look: "Look for a limit in a schedule, an order form or a linked agreement.",
        example: ["", "No clause sets a maximum liability", ""],
      },
      {
        id: "liability_outside_cap",
        title: "Some liability falls outside the limit",
        meaning: "There is a limit, but some claims are not covered by it.",
        look: "Read the exceptions and ask which side is more likely to face them.",
        example: ["limited to fees paid, ", "except for data breaches", ""],
      },
      {
        id: "one_sided_indemnity",
        title: "Only one party gives an indemnity",
        meaning: "One side covers the other's losses and gets no matching protection.",
        look: "Ask whether it should go both ways, and whether it is limited.",
        example: ["", "The Client shall indemnify the Supplier", " against all claims"],
      },
      {
        id: "one_sided_termination",
        title: "Only one party can end the contract without cause",
        meaning: "One side can walk away at any time. The other cannot.",
        look: "Ask for the same right, or for notice and a fair payment.",
        example: ["", "The Supplier may end this Agreement at any time", " for any reason"],
        limit: "Shown as “possible” only. It adds nothing to the score.",
      },
      {
        id: "auto_renewal",
        title: "Renews automatically",
        meaning: "The contract carries on for another term unless someone stops it in time.",
        look: "Find the deadline to stop it and put it in a calendar.",
        example: ["", "renews for successive one-year terms", " unless either party gives notice"],
      },
      {
        id: "broad_non_compete",
        title: "Broad non-compete",
        meaning: "A ban on competing that is worldwide, or lasts more than two years after the end.",
        look: "Check the activities, places and time it covers.",
        example: ["shall not compete ", "anywhere in the world", " for the term"],
        limit: "Shown as “possible” only. No contract in our test set raised it, so it is not measured.",
      },
      {
        id: "unilateral_amendment",
        title: "One party can change terms or prices on its own",
        meaning: "Prices or terms may change after signing without the other side agreeing.",
        look: "Look for notice, a limit on changes, or a right to leave.",
        example: ["", "The Supplier may change these terms at any time", ""],
        limit: "Shown as “possible” only. It was right in 6 of 10 test contracts, too few to score.",
      },
    ],
  },
];

export const CHECK_COUNT = CHECK_GROUPS.reduce((sum, group) => sum + group.checks.length, 0);
