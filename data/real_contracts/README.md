# Real Contracts Evaluation Dataset Layout

This directory holds real public contracts and evaluation questions for the `eval/eval_real.py` harness.
All files in this directory other than this `README.md` are ignored by `.gitignore` and must never be committed.

## Directory Structure

- `development/` — PDFs for the development split, named by contract ID (e.g. `R01.pdf`, `G03.pdf`, `T01.pdf`).
- `held_out/` — PDFs for the held-out split, named by contract ID.
- `collection.csv` — Manifest mapping each contract ID to its bucket, split, and metadata.
- `questions.csv` — Evaluation questions for the contracts.
- `HELD_OUT_LOCKED` — Sentinel file that must exist before `eval/eval_real.py --split held_out` (or `all`) will run, confirming the commit is frozen.

## `collection.csv` Schema

Columns:
`id,bucket,split,name,url,format,length,notes`

Example (fictional):
```csv
id,bucket,split,name,url,format,length,notes
F01,commercial,development,Acme Services Agreement,https://example.com/acme-msa.pdf,pdf,12,Synthetic example
F02,employment,development,Northstar Offer Letter,https://example.com/northstar.pdf,pdf,4,Synthetic example
F03,privacy,held_out,Beacon Data Addendum,https://example.com/beacon-dpa.pdf,pdf,8,Synthetic example
```

## `questions.csv` Schema

Columns:
`contract_id,question_id,question,type,expected_answer,key_phrases,source_clause_or_page`

- `type`: one of `fact`, `yes_no`, `unanswerable`, `near_miss`
- `key_phrases`: semicolon-separated phrases that a correct answer must contain (case- and whitespace-insensitive)

Example (fictional contract `F01`):
```csv
contract_id,question_id,question,type,expected_answer,key_phrases,source_clause_or_page
F01,F01-Q1,What is the notice period for convenience termination?,fact,Either party may terminate with 30 days prior written notice.,30 days;written notice,Clause 9.2
F01,F01-Q2,Does the agreement allow automatic renewal?,yes_no,Yes. The agreement renews annually unless notice is given.,yes;renews annually,Clause 3.1
F01,F01-Q3,What is the penalty fee for late hardware delivery?,unanswerable,The contract does not specify a late hardware delivery fee.,,N/A
```
