# What the public website may claim

Every factual statement on the public pages must match this list. `frontend/tests/landing-honesty.test.tsx` fails if a known false claim returns. Reviewed 2026-12-27.

## Numbers

All come from [evaluation.md](evaluation.md).

| On the page | Evidence | Said next to it |
| :--- | :--- | :--- |
| 100.0% precision, PDF forensics | Module 3 benchmark | Synthetic test files |
| 33/33 amounts, 34/34 dates, 40/47 parties | Consistency table | Synthetic contracts |
| 15 of 52 deleted clauses found | Consistency table | Called a weak spot |
| 83 of 100 unseen CUAD contracts scored low | Integrity band table | 17 scored medium, none high |
| 94 of 99 planted changes, per contract | `eval/results/independent_tamper.json` | Checks were improved using the same 11 contracts |
| 0 of 120 clean synthetic files flagged; 9% to 13% of clean CUAD-derived files | Integrity band table | Both shown together |

The page used to say 87.0% for CUAD. That came from the consistency checks alone. 83.0% is the integrity band that users see.

## Hidden until true

Commented out, not deleted. Search for `HIDDEN` in `frontend/src`.

| Section | Bring it back when |
| :--- | :--- |
| Customer logos ("Trusted by") and the "Customers" menu links | Real customers agree to be shown |
| Customer stories | There is real feedback. The quotes in the component are placeholders |
| SOC 2, HIPAA and GDPR seals | Aeqi holds the certification |

## Not claimed

- Reading scanned files (not built yet).
- Detecting fraud or forged handwriting. Aeqi checks digital signatures, and does not confirm who signed.
- Installable packages, a public API, webhooks or a choice of hosting region.
- That Ask is available. It is marked "Not open yet".
