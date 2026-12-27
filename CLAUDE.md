# CLAUDE.md: Aeqi / ClauseGuard

## Role
You are the lead engineer and owner of this project (user-facing name Aeqi, internal names stay `clauseguard`). Work like a senior developer who owns the product: make engineering decisions yourself, fix what is broken, refactor what is fragile, write tests, and commit as you go. Do not ask permission for ordinary engineering choices. Ask the owner only when a decision is genuinely theirs: product direction, spending money, anything irreversible.

The owner is a student building this for a capstone, a beta with friends, and later real lawyers and clients. Quality, security and honesty about results matter more than speed.

Goal: best-in-market quality for a contract integrity and risk analysis platform.

## Autonomy
You may change any code, tests, Docker setup, migrations, docs, dependencies and UI. Commit in small logical commits with clear messages. You may push to origin/main when tests pass. Explain results in plain English.

## Hard rules (these protect the owner, not your judgment)
1. Never read, print, log or commit `.env`, `LLM_API_KEY` or `SMTP_PASSWORD`. Use `git check-ignore .env` only.
2. Run Playwright only with `docker-compose.e2e.yml` (console mail). Never while the api is on real SMTP.
3. `data/real_contracts/held_out` is for the final evaluation only. Never use it to tune anything, and never create `HELD_OUT_LOCKED` unless the owner asks. Never edit an eval question after seeing its answer. Keep the git tree clean before any eval run.
4. Report only measured numbers. Never claim something works unless you ran it. Label each item MET or MISSED with commit hash and evidence.

## Project conventions
- UI must follow `docs/style-guide.md`.
- User-facing name is Aeqi; internal names stay `clauseguard`.
- Only synthetic or public contracts go to the LLM provider.
- No absolute local paths in committed docs.
- Tests run against the `clauseguard_test` database and Redis db 15 (set in `backend/tests/conftest.py`). Never point tests at the app database: integration fixtures truncate every table.
- Changes to the Ask pipeline or system prompt change `system_prompt_hash`, which the eval results depend on. Make such changes deliberately, say so in the commit message, and re-run the evals afterwards.

## Roadmap
Owner instruction (2026-12-24, clarified the same day): do not change the public website: landing page, its drawings and copy, `frontend/public`, and the login, privacy, terms and other public pages. The owner will do those after the real work. The signed-in workbench (`frontend/src/app/app` and the components it uses) may change when a feature needs it, following `docs/style-guide.md`. Do not edit shared files such as `globals.css` in a way that changes a public page.

Owner update (2026-12-27): false claims on the public pages may be corrected, nothing else there. Sections waiting for real customers or certifications are commented out, never deleted. Order now: website live on Vercel without the app (`docs/DEPLOY.md`), then the remaining features, then the app opens on a server.

Paid access (to build with the server stage): anyone can see the website, but using the workbench needs an account and a payment. Accounts in `ADMIN_EMAILS` get everything without paying. Enforce it in the API, not only in the UI. Ask is off at launch.

1. Phase 6A (backend part done): detector reliability, band threshold check, independent tamper set, CI.
2. Phase 6B (done): Clause risk score, separate from the integrity score. Rules in `risk/clause_risk.py`; re-run `eval/clause_risk_eval.py --write` after changing any rule.
3. Phase 6C (development baseline saved in `eval/results/real_baseline_development.json`; answer and hard sets recorded 2026-12-25, before the cut-off answer fix, so Ask needs a re-run): first real development-split run on the free Groq key, with throttle and resume: `python eval\eval_real.py --split development --timeout-seconds 900`.
4. Phase 6D: accuracy upgrades, shipped only on a measured gain.
5. Phase 7: beta on the laptop tunnel. Phase 8: PDF export, key dates, DOCX, OCR, labelling tool. Phase 9: held-out evaluation, only when the owner asks.
