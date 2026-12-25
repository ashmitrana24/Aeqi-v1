<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/aeqi-stack-lockup-white.svg">
    <img alt="Aeqi" src="docs/assets/brand/aeqi-stack-lockup-black.svg" width="260">
  </picture>
</p>

<p align="center">
  <strong>Contract integrity and risk review, with evidence for every flag.</strong><br>
  Upload a contract PDF. Aeqi checks the file for tampering, the text for internal contradictions,<br>
  extracts key terms, and answers questions with citations to the exact clause.
</p>

<p align="center">
  <a href="#getting-started">Getting started</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#testing">Testing</a> ·
  <a href="docs/evaluation.md">Evaluation</a> ·
  <a href="DECISIONS.md">Decisions</a>
</p>

---

> [!IMPORTANT]
> Aeqi is a review aid. It shows a human reviewer what to look at and why. It does not decide that a
> contract is fraudulent or legally sound, and it is not legal advice.

Aeqi is the product name. The code, packages and services use the internal name `clauseguard`.

| Workbench | Contract report |
| :---: | :---: |
| ![Workbench home](docs/screenshots/home-desktop-light.png) | ![Contract report](docs/screenshots/report-desktop-light.png) |

## Features

- **PDF forensics.** Finds incremental saves that changed amounts or dates, hidden and invisible text,
  white-out overlays, broken digital signatures, suspicious metadata and active content (JavaScript, `/Launch`).
- **Word upload.** Accepts `.docx`, converts it to PDF for review, and reports tracked changes, comments and
  hidden text. Tracked changes are read as if accepted. Edit history and signatures cannot be checked in a Word file.
- **Consistency checks.** Deterministic rules for figure/word mismatches (`thirty (45) days`), impossible
  date orders, dangling cross-references, undefined parties, duplicate and missing clause numbers.
- **Clause classification and key terms.** Labels clauses across 45 legal categories and extracts
  governing law, term, renewal, liability caps, payment and notice terms.
- **Transparent risk summary.** A 0–100 score and low / medium / high band from fixed, documented weights.
  Every finding says what it means, what to check, and where it is on the page.
- **PDF report.** One download with both scores, every finding and term explained in plain English, key terms,
  a clause list, what was and was not checked, and the file's SHA-256 fingerprint. Carries the Aeqi watermark.
- **Ask.** Grounded Q&A over one contract. Answers cite clause IDs and verbatim quotes, a verifier checks
  each citation against the source, and the model abstains when the contract does not say.
- **Compare.** Aligns two versions of a contract through renumbering and moves, and reports only material
  changes (amounts, dates, parties, obligations, added or removed clauses). LLM-free.
- **Accounts.** Email sign-up with verification, Argon2id passwords, server-side sessions, CSRF protection,
  rate limits, and per-user document isolation.

## Architecture

```mermaid
flowchart LR
  B[Browser] --> W[web<br>Next.js 16]
  W -->|/api proxy| A[api<br>FastAPI]
  A --> P[(PostgreSQL 16)]
  A --> S[(File store<br>SHA-256 addressed)]
  A -->|enqueue| R[(Redis 7 Streams)]
  R --> K[worker]
  K --> P
  K --> S
  K --> F[parse → forensics → consistency<br>→ clauses → risk summary]
  A -.->|Ask only, optional| L[LLM provider]
```

Uploads are validated, hashed and stored, then queued on a Redis Stream. Workers run the analysis
pipeline with leases, crash recovery and a dead-letter queue. Everything except Ask is deterministic
and runs offline. Ask calls the configured LLM provider (`fake`, `none`, `anthropic`, `openai`-compatible
or `ollama`). If the model cannot generate an answer, Ask shows the closest matching clauses instead.

| Layer | Technology |
| :--- | :--- |
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS v4, Radix UI, TanStack Query, react-pdf |
| API and workers | Python 3.11+, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2 |
| PDF analysis | PyMuPDF, pyHanko |
| Word conversion | LibreOffice, in a container with no internet access |
| Data | PostgreSQL 16, Redis 7 (Streams) |
| Testing | pytest, Vitest, Testing Library, Playwright, axe-core |

## Repository layout

```
backend/     FastAPI app, worker, analysis engines, Alembic migrations, tests
  src/clauseguard/
    api/  auth/  db/  queue/  worker/  storage/  parsing/  mail/
    forensics/  consistency/  clauses/  risk/  ask/  compare/  llm/
converter/   Word-to-PDF service (LibreOffice)
frontend/    Next.js app: landing, auth, workbench; Vitest unit and Playwright e2e tests
datagen/     Synthetic contract generator with labelled tampering, used to build eval data
eval/        Evaluation scripts for real and synthetic contracts
docs/        API contracts, style guide, evaluation history, screenshots, brand assets
DECISIONS.md Architecture decision records
```

## Getting started

### Prerequisites

- Docker with Docker Compose
- For local development without Docker: Python 3.11+, Node.js 20+

### Run with Docker Compose

```bash
cp backend/.env.example .env     # then fill in the values; never commit .env
docker compose up --build
```

| Service | URL |
| :--- | :--- |
| Web app | http://localhost:3000 |
| API docs (OpenAPI) | http://localhost:8000/docs |
| PostgreSQL | localhost:5432 |
| Redis | localhost:6379 |

The `migrate` service applies database migrations before `api` and `worker` start.

### Configuration

Settings are read from environment variables (see `backend/src/clauseguard/config.py` for every option
and its default). The ones you are most likely to change:

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `SECRET_KEY` | insecure dev value | Session signing. Always set a long random value outside local development. |
| `MAIL_BACKEND` | `console` | `console` writes emails to `storage/mails`; `smtp` sends them. |
| `SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL` | empty | Only for `MAIL_BACKEND=smtp`. |
| `LLM_PROVIDER` | `fake` | `none`, `fake`, `anthropic`, `openai` or `ollama`. |
| `LLM_MODEL`, `LLM_API_KEY`, `LLM_BASE_URL` | | Provider model, key and endpoint for Ask. |
| `REQUIRE_EMAIL_VERIFICATION` | `true` | Users must verify their email before uploading or asking. |
| `MAX_UPLOAD_BYTES`, `MAX_PAGES` | 25 MB, 500 | Upload limits. |
| `CONVERTER_URL` | empty | Address of the Word converter. Docker Compose sets it. Empty means only PDF uploads are accepted. |
| `ADMIN_EMAILS` | empty | Comma-separated emails allowed to use admin-only features. Accounts must be verified. Check with `GET /v1/admin/whoami`. |

> [!WARNING]
> Ask sends contract excerpts to the configured LLM provider. Use only synthetic or public contracts
> with a hosted provider, or run a local model (`ollama`) for anything confidential.

### Local development

```bash
# Services
docker compose up -d postgres redis

# Backend (from backend/)
pip install -e ".[dev]"
alembic upgrade head
uvicorn clauseguard.api.main:app --reload --port 8000   # terminal 1
python -m clauseguard.worker.main                       # terminal 2

# Frontend (from frontend/)
npm install
npm run dev
```

After changing an API schema, regenerate the frontend types with `npm run gen:api` in `frontend/`.

## Testing

| Suite | Command | Size |
| :--- | :--- | :--- |
| Backend unit and integration | `pytest` (from the repo root) | 829 tests |
| Frontend unit | `cd frontend && npm test` | 123 tests |
| End-to-end and accessibility | `cd frontend && npx playwright test` | 98 tests, desktop and mobile |
| Lint | `ruff check backend` · `cd frontend && npm run lint` | |
| Types | `cd frontend && npx tsc --noEmit` | |

> [!CAUTION]
> - Backend tests use the `clauseguard_test` database and Redis db 15, set in `backend/tests/conftest.py`.
>   Integration fixtures truncate every table, so never point them at the app database.
> - Run Playwright only against the console-mail stack, so tests never send real email:
>   `docker compose -f docker-compose.yml -f docker-compose.e2e.yml up -d --build`.
>   The suite refuses to start otherwise. See [docs/BETA.md](docs/BETA.md).

## Evaluation

Results are recorded per module, with the dataset and commit that produced them, in
[docs/evaluation.md](docs/evaluation.md). Metric definitions are in
[docs/eval-definitions.md](docs/eval-definitions.md). Highlights, all on synthetic or public (CUAD) data:

| Area | Result | Data |
| :--- | :--- | :--- |
| PDF forensics | 100% precision, 100% recall, 0% clean false positives | Labelled synthetic set |
| Consistency, clean false positives | 0 of 120 contracts | Synthetic, seed 4242 |
| Consistency, `clause_delete` recall | 28.8%, **missed** the 80% target | Synthetic, seed 4242 |
| Clause classification | Micro F1 64.9% (P 66.5%, R 63.4%) | 4,321 held-out CUAD clauses |
| Ask citation validity | 98.8% (84 of 85) | Mixed synthetic and CUAD set |

The final evaluation on real contracts (`eval/eval_real.py`, held-out split) has not been run yet.

## Documentation

| Document | Contents |
| :--- | :--- |
| [docs/auth-api.md](docs/auth-api.md) | Sign-up, sessions, CSRF, user isolation |
| [docs/ask-api.md](docs/ask-api.md) | Ask endpoints, SSE stream format, TypeScript types |
| [docs/compare-api.md](docs/compare-api.md) | Version comparison API |
| [docs/EMAIL.md](docs/EMAIL.md) | Email setup and templates |
| [docs/BETA.md](docs/BETA.md) | Beta deployment and switching mail modes |
| [docs/style-guide.md](docs/style-guide.md) | UI tokens, typography, components |
| [DECISIONS.md](DECISIONS.md) | Architecture decision records |
| [backend/README.md](backend/README.md) · [frontend/README.md](frontend/README.md) · [datagen/README.md](datagen/README.md) | Per-package detail |

## Roadmap

- [x] Analysis pipeline, risk summary, Ask, Compare, accounts
- [x] Critical backend fixes (event-loop blocking, Redis rate limits, test isolation)
- [x] Workbench design foundation and brand identity
- [ ] Workbench screen redesign
- [ ] Auth hardening (session rotation, enumeration, IDOR tests, admin role)
- [ ] First real-contract development evaluation
- [ ] Beta pack: invite codes, HTTPS tunnel, upload limits, feedback export

## Security

Please report vulnerabilities privately to the maintainer rather than in a public issue.
Never commit `.env` or any API key; `.env` is gitignored.

## License

No license has been chosen yet. All rights reserved by the author until one is added.
