# What the public website may claim

Every factual statement on the public pages must match this list. `frontend/tests/landing-honesty.test.tsx` fails if a known false claim returns. Reviewed 2026-12-28.

## Numbers

The benchmark section takes every count from `frontend/src/lib/constants/benchmarks.ts`. `frontend/tests/benchmarks.test.tsx` compares each one with the results files in `eval/results/`. To change a figure, run the evaluation again and update the file name, date and commit. Details are in [evaluation.md](evaluation.md).

| On the page | Evidence | Said next to it |
| :--- | :--- | :--- |
| 227 of 274 planted changes, seven kinds | `integrity_calibration_20261228.json` | Most files were used while building the checks; two kinds are not counted |
| 13 of 52 deleted clauses | Same file | Named as the weakest result |
| 94 of 99 changes to real contracts, nine kinds | `independent_tamper_20261228.json` | Checks were improved using the same 11 contracts |
| 62 of 510 CUAD contracts flagged | `cuad_band_20261228.json` | 59 medium, 3 high; some contain real mistakes; text only |
| 0 of 120 generated PDFs, 3 of 30 with real wording, 1 of 11 real PDFs flagged | The first two files | Shown together |

The sample contract in the closing section (`ContractScanSheet.tsx`) shows four problems. A PDF with the same text was run through the forensic and consistency checks on 2026-12-28 and gave exactly those four findings. Run it again if the text changes.

The page used to say 87.0%, then 83.0%, of 100 unseen CUAD contracts scored low. Neither is used now: the 83.0% had no script or results file, and those contracts are no longer unseen.

## Pages behind the navigation bar

Added 2026-12-28. `frontend/tests/site-pages.test.tsx` checks that every link works and compares the content below with its source.

| Page | What it states | Source |
| :--- | :--- | :--- |
| `/benchmarks` | Clause risk rules, version comparison and clause labels, besides the landing page figures | `clause_risk.json`, `compare_results_latest.json`, `final_honest_evaluation.json` |
| `/checks` | 26 checks, their titles, and which ones never add to a score | `risk/catalog.py`, `risk/clause_risk.py`, `parsing/word.py`, `consistency/parties.py` |
| `/samples` | Score, band and findings of three sample PDFs | `sample_findings.json`, written by `eval/sample_findings.py` |
| `/docs` | Limits of the low, medium and high bands | `config.py`, `risk/clause_risk.py`, `risk/aggregate.py` |
| `/blog` | Results on 510 contracts; the first run of the outside-tools test (0 of 9 and 5 of 9) | `cuad_band_20261228.json`; the table in [evaluation.md](evaluation.md), which no test compares |
| `/pricing` | Invitation only, no payment taken, no price set, a charge is planned | Owner decision. Change this page before any payment is asked for |
| `/source` | The code is public, has no licence and is not open source | `README.md` |

Menu names changed because the old ones promised something that does not exist: "Agents" is now "Checks" (Aeqi has no agents), "Templates" is "Samples", and "Open source" is "Source code" (no licence has been chosen).

## Hidden until true

Commented out, not deleted. Search for `HIDDEN` in `frontend/src`.

| Section | Bring it back when |
| :--- | :--- |
| Customer logos ("Trusted by") and the "Customers" menu links | Real customers agree to be shown |
| Customer stories | There is real feedback. The quotes in the component are placeholders |
| X and LinkedIn icons in the footer | Aeqi has its own accounts. They used to open the home pages of X and LinkedIn |
| SOC 2, HIPAA and GDPR seals | Aeqi holds the certification |

## Not claimed

- Reading scanned files (not built yet).
- Detecting fraud or forged handwriting. Aeqi checks digital signatures, and does not confirm who signed.
- Installable packages, a public API, webhooks or a choice of hosting region.
- That Ask is available. It is marked "Not open yet".
