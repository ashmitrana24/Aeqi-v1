"""Plain explanations for the PDF report: what a point means, why it matters, what to do.

Fixed text, written for a reader who is not a lawyer. It must never claim more than the
check can show: a finding is a reason to look, not proof of fraud.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Guidance:
    means: str
    why: str
    steps: tuple[str, ...]


FINDINGS: dict[str, Guidance] = {
    "hidden_text": Guidance(
        "The file contains text that a person reading the page would not see. It may be the same colour as the page, too small to "
        "read, placed outside the page, or covered by a white box.",
        "The page you read and the text stored in the file are not the same. Someone could later point to words you never saw. "
        "Hidden text can also mislead software that reads the contract. It can have an innocent cause, such as a badly made template.",
        ("Read the hidden words quoted below and decide whether they would matter to you.",
         "Ask the sender why they are there.",
         "Ask for a clean copy without them, and sign only that copy."),
    ),
    "tracked_changes": Guidance(
        "The Word file still holds suggested additions or deletions that nobody has accepted or rejected.",
        "The wording is not final. This is normal while a contract is being negotiated, but not in a copy that is ready to sign. This "
        "report reads the contract as if every change had been accepted.",
        ("Open the file in Word and use the Review tab to see each change and who made it.",
         "Agree on each change with the other side, then accept or reject it.",
         "Upload the final version and check it again before signing."),
    ),
    "word_comments": Guidance(
        "The Word file has comments in the margin. They are not part of the contract, and this report did not analyse them.",
        "A comment may show a point that is still open, or a private note that was not meant for you.",
        ("Read the comments in Word and check that each open point is settled.",
         "Have the comments removed before the contract is signed."),
    ),
    "signature_invalid": Guidance(
        "The file has a digital signature that no longer matches the file's contents, or that could not be confirmed.",
        "A digital signature is meant to show that nothing changed after signing. If it does not match, it cannot be used to show that.",
        ("Do not rely on this signature.",
         "Open the file in a PDF reader that shows signature details and read its message.",
         "Ask the signer to confirm the text and sign a fresh copy."),
    ),
    "post_signature_modification": Guidance(
        "Something was added or changed in the file after it was digitally signed.",
        "The person who signed may not have seen or agreed to the later change.",
        ("Find out what was changed and who changed it.",
         "Compare this file with the signer's own copy.",
         "If the change is meant to stay, have everyone sign again."),
    ),
    "incremental_update": Guidance(
        "The PDF was changed and saved again after it was first made. The earlier version is still stored inside the file, so the two "
        "can be compared.",
        "Contract PDFs are usually made once from the final text. A later change to an amount, date or name may mean that this is not "
        "the version that was agreed. Some changes are harmless, such as filling in a form or adding a signature.",
        ("Look at the exact words that were removed and added, shown below.",
         "Ask the sender who made the change, when, and why.",
         "Compare the page with an earlier copy, such as one from your email."),
    ),
    "metadata_anomaly": Guidance(
        "The file's own record of when it was made, or with which program, looks unusual or contradicts itself.",
        "This can happen when a file was edited or its dates were altered. It also happens for harmless reasons, such as a wrong "
        "computer clock or a converted file. By itself it proves nothing.",
        ("See whether other findings in this section point the same way.",
         "If the date the file was made matters to you, ask the sender for the original file or email."),
    ),
    "active_content": Guidance(
        "The file contains something that can act when it is opened, such as a script or a command to start another program.",
        "A contract does not normally need this. It could change what is shown on screen, or be a security risk.",
        ("Do not allow the file to run anything if your PDF reader asks.",
         "Ask for a plain PDF without scripts.",
         "If you do not know the sender, have the file checked for malware."),
    ),
    "annotation_overlay": Guidance(
        "A note, box or stamp lies on top of the page and may cover part of the contract text.",
        "What you see may differ from the text underneath, and an overlay can often be moved or removed later.",
        ("Open the file in a PDF reader and click or move the overlay to see what is beneath.",
         "If the overlay changes a term, ask for a new copy with the change written into the text."),
    ),
    "detector_error": Guidance(
        "One of the checks stopped because of an error, so part of the file was not examined.",
        "This is not a problem found in the contract. It means that there is a gap in this review.",
        ("See section 8 for the check that failed.",
         "Upload the file again, or ask the sender for a freshly made PDF."),
    ),
    "figure_words_mismatch": Guidance(
        "The same amount is written once in figures and once in words, and the two do not agree.",
        "It is unclear which amount applies, and each side can argue for the one that suits it. Courts often give more weight to the "
        "words, but this depends on the law and on the contract.",
        ("Find the agreed amount in your quotation, emails or order form.",
         "Have the wrong amount corrected in the contract before anyone signs.",
         "Do not rely on a spoken promise about which one is right."),
    ),
    "percentage_amount_mismatch": Guidance(
        "The contract states a percentage and the amount it comes to, but the calculation gives a different result.",
        "Someone could be charged too much or too little, and it is unclear whether the percentage or the amount decides.",
        ("Repeat the calculation with the numbers shown below.",
         "Ask which number was agreed and have the other one corrected.",
         "Check any total that was built from the wrong number."),
    ),
    "date_order_conflict": Guidance(
        "A date that should come later, such as the end of the contract, falls before a date that should come first.",
        "Read literally, the contract could end before it begins. That puts deadlines, payments and renewal in doubt.",
        ("Check for a typing mistake, most often in the year.",
         "Have the date corrected in every place where it appears."),
    ),
    "effective_date_conflict": Guidance(
        "The contract gives more than one date for when it takes effect.",
        "Notice periods, payment dates and the end of the contract are often counted from this date, so each of them becomes uncertain.",
        ("Agree on one starting date.",
         "Have every mention changed to that date, or to one defined term."),
    ),
    "term_length_conflict": Guidance(
        "The stated length of the contract does not match the time between its start and end dates.",
        "It is unclear when the contract ends, and so when payments stop and when notice must be given. This check can also be "
        "confused by a period that belongs to another duty, such as confidentiality.",
        ("Read the quoted clause and check that the period is really the length of the contract.",
         "If it is, agree on the end date and have the other statement corrected."),
    ),
    "party_name_variant": Guidance(
        "One of the parties is named in slightly different ways in different places.",
        "A small spelling difference may be only a typing mistake, but it can also point to a different company. That matters when you "
        "need to know who owes you something.",
        ("Look up the exact registered name of the company.",
         "Have the same name used everywhere, including in the signature block."),
    ),
    "unknown_party_entity": Guidance(
        "The text names a company or person that was not introduced as a party to the contract.",
        "It may be a related company, a bank or a subcontractor. It may also be left over from another customer's contract.",
        ("Ask who this is and what part they play.",
         "If they have duties under the contract, they should be named and should sign.",
         "If the name is left over from a template, have it removed and read that clause again with care."),
    ),
    "dangling_reference": Guidance(
        "The contract points to a clause that could not be found in this file.",
        "The rule it relies on may have been deleted, renumbered, or never included. You cannot know what you are agreeing to there.",
        ("Search the contract for the subject, in case the clause has a different number.",
         "Ask for the missing clause, or have the number corrected.",
         "Check whether the clause is in a schedule or a separate document that you did not receive."),
    ),
    "duplicate_clause_number": Guidance(
        "Two or more clauses have the same number.",
        "When another clause or a letter refers to that number, it is unclear which clause is meant.",
        ("Read both clauses and check that they do not contradict each other.",
         "Have one of them renumbered, along with every reference to it."),
    ),
    "numbering_gap": Guidance(
        "A number is missing from the clause numbering.",
        "A clause may have been taken out. That may be deliberate, but you should know what was removed.",
        ("Ask the sender what the missing clause said.",
         "Compare with an earlier draft if you have one."),
    ),
}

TERMS: dict[str, Guidance] = {
    "no_liability_cap": Guidance(
        "Aeqi did not find a clause that limits how much one party can be made to pay the other.",
        "Without a limit, a single serious mistake could lead to a claim far larger than the value of the contract. This matters most to "
        "the party doing the work. For the party paying for it, having no limit can be an advantage.",
        ("Look for a limit in schedules, order forms or a linked master agreement.",
         "If you carry the risk, consider asking for a limit. It is often set as a multiple of the fees.",
         "Check that your insurance would cover a large claim."),
    ),
    "liability_outside_cap": Guidance(
        "The contract limits liability, but lists some claims that the limit does not cover.",
        "For those claims, the amount payable has no agreed ceiling. Exceptions are common, but a wide list can make the limit almost "
        "useless.",
        ("Read the list of exceptions one by one.",
         "Work out which party is more likely to face each of those claims.",
         "Consider asking for a higher separate limit in place of no limit."),
    ),
    "one_sided_indemnity": Guidance(
        "One party promises to cover the other's losses from certain claims. Aeqi did not find a matching promise in return.",
        "The party giving this promise may have to pay for claims brought by outsiders, including legal costs. The other party carries no "
        "equal duty.",
        ("Check which party gives the promise. If it is you, read exactly which claims it covers.",
         "Consider asking for the same promise in return.",
         "Check whether the promise is limited in amount, or to losses you caused."),
    ),
    "one_sided_termination": Guidance(
        "One party may end the contract without giving a reason. Aeqi did not find the same right for the other party.",
        "One side can leave when it likes while the other must stay until the end or prove a serious breach.",
        ("Check whether you have a similar right elsewhere in the contract.",
         "Check the notice period and what is paid for work already done.",
         "Consider asking for the same right, or for a longer notice period."),
    ),
    "auto_renewal": Guidance(
        "The contract continues for another period by itself unless someone stops it.",
        "If you miss the deadline to cancel, you may have to pay for a whole further period.",
        ("Find the last day on which you can cancel, and put a reminder in your calendar well before it.",
         "Check how notice must be given, for example by email or by post.",
         "Check whether the price can rise when the contract renews."),
    ),
    "broad_non_compete": Guidance(
        "One party agrees not to do competing business, and the restriction is very wide or lasts a long time.",
        "It could stop that party from taking on normal work after the contract ends. Whether such a rule can be enforced depends "
        "strongly on local law.",
        ("Check exactly which activities, places and time the restriction covers.",
         "Consider asking for a smaller area, a shorter time, or a list of named competitors.",
         "Ask a local lawyer whether it can be enforced where you work."),
    ),
    "unilateral_amendment": Guidance(
        "One party may change prices or terms without needing the other to agree.",
        "The deal you sign today may not be the deal you have later.",
        ("Check whether you must be told in advance, and how long before.",
         "Check whether you may leave without a penalty if you do not accept the change.",
         "Consider asking for a limit on price rises, or for changes to need your written consent."),
    ),
}
