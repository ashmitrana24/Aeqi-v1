<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/aeqi-stack-lockup-white.svg">
    <img alt="Aeqi" src="docs/assets/brand/aeqi-stack-lockup-black.svg" width="260">
  </picture>
</p>

<p align="center">
  <strong>Check a contract before you sign it.</strong><br>
  Aeqi looks for signs of tampering, contradictions and risky terms, and shows you the evidence.
</p>

<p align="center">
  <a href="https://aeqi-v1.vercel.app"><strong>aeqi-v1.vercel.app</strong></a><br>
  The website is live. The app is open by invitation only; you can also <a href="#quick-start">run it yourself</a>.
</p>

<p align="center">
  <a href="https://github.com/ashmitrana24/Aeqi-v1/actions/workflows/ci.yml"><img alt="CI status" src="https://github.com/ashmitrana24/Aeqi-v1/actions/workflows/ci.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <a href="#what-it-does">What it does</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#development">Development</a> ·
  <a href="#how-accurate-is-it">Accuracy</a>
</p>

![A contract report in Aeqi, with the integrity score and the most serious findings](docs/screenshots/report-desktop-light.png)

> [!IMPORTANT]
> Aeqi helps a person review a contract. It is not legal advice, and it cannot prove that a file is genuine.

## What it does

Upload a contract as a PDF or Word (`.docx`) file. Aeqi gives you:

| Feature | What you get |
| :--- | :--- |
| **Integrity score** | Signs that the file was changed, such as edits made after it was created, hidden text or a broken digital signature. Also contradictions, such as an amount that differs in figures and in words. |
| **Clause risk score** | Terms that often need a closer look, such as no liability limit, automatic renewal or a one-sided right to end the contract. |
| **Key terms** | Governing law, notice periods, renewal, liability limit and payment time in one place. |
| **Ask Aeqi** | Answers to your questions about the contract, with links to the clauses they come from. |
| **Compare** | The changes that matter between two versions of a contract. |
| **PDF report** | A download that explains every finding in plain English and lists what was not checked. |

Both scores go from 0 to 100. A higher score means there is more to check.

### See the evidence on the page

Each finding shows what was found, where it is and what to check next.

![A finding next to the contract page, with the affected text highlighted](docs/screenshots/findings-panel.png)

### Review risky terms

![The Clause risk tab, listing terms to review](docs/screenshots/clause-risk-panel.png)

### Download a full report

![Three pages from a downloaded PDF report](docs/screenshots/pdf-report.png)

All contracts in these screenshots are made up.

## How it works

```mermaid
flowchart LR
  U[You upload<br>a PDF or Word file] --> API[API checks<br>and stores it]
  API --> Q[Redis queue]
  Q --> W[Worker]
  W -->|Word files only| C[Converter<br>makes a PDF]
  C --> W
  W --> DB[(PostgreSQL)]
  DB --> R[Scores, findings<br>and PDF report]
```

1. **Upload.** The API checks the file, stores it and adds a job to the queue.
2. **Convert.** A Word file is turned into a PDF in a separate container with no internet access.
3. **Read.** The worker takes out the text and splits it into clauses.
4. **Check.** It looks for tampering and contradictions, labels each clause and picks out the key terms.
5. **Score.** Fixed rules turn the findings into the two scores. The same file always gets the same scores.
6. **Review.** You read the results in the browser, ask questions or download the report.

Steps 1 to 5 run on your own machine and use no chatbot. Only **Ask Aeqi** and the optional **Explain**
buttons use a large language model (LLM), and you choose which one.

## Tech stack

| Part | Built with |
| :--- | :--- |
| Web app | Next.js 16, React 19, TypeScript, Tailwind CSS 4, Radix UI, TanStack Query, react-pdf |
| API and worker | Python 3.11, FastAPI, Pydantic 2, SQLAlchemy 2, Alembic |
| PDF checks and reports | PyMuPDF, pikepdf, pyHanko |
| Clause labels | scikit-learn, plus written rules |
| Word conversion | LibreOffice |
| Data and queue | PostgreSQL 16, Redis 7 |
| LLM (optional) | Anthropic, Ollama, or any service with an OpenAI-style API, such as Groq |
| Tests | pytest, Vitest, Playwright, axe-core |
| Running it | Docker Compose, GitHub Actions |

## Quick start

You need [Docker](https://docs.docker.com/get-docker/) with Docker Compose.

**1. Get the code and create your settings file.**

```bash
git clone https://github.com/ashmitrana24/Aeqi-v1.git
cd Aeqi-v1
cp backend/.env.example .env
```

**2. Open `.env` and set these values.** Never commit this file.

| Setting | Value to start with | What it does |
| :--- | :--- | :--- |
| `SECRET_KEY` | A long random text | Protects user sessions. |
| `MAIL_BACKEND` | `console` | Saves emails to a file instead of sending them. |
| `LLM_PROVIDER` | `fake` | Gives test answers in Ask, so you need no API key. |

**3. Start the app.**

```bash
docker compose up --build
```

**4. Open http://localhost:3000 and sign up.** In `console` mode your verification link is saved inside the
API container. Print it with:

```bash
docker compose exec api sh -c "cat storage/mails/*"
```

**5. Upload a contract**, or pick one under **Try a sample**.

### Use a real model for Ask

Set these in `.env`, then run `docker compose up -d api`. This example uses Groq:

```bash
LLM_PROVIDER=openai
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=openai/gpt-oss-120b
LLM_API_KEY=your-key
```

> [!WARNING]
> Ask sends parts of the contract to the model you choose. Do not use a hosted model for confidential
> contracts. Run a local one with `LLM_PROVIDER=ollama` instead.

Every setting and its default is in [`config.py`](backend/src/clauseguard/config.py).

## Development

You need Python 3.11 or newer, Node.js 24 and Docker. The code uses the internal name `clauseguard`.

```bash
# Database and queue
docker compose up -d postgres redis

# Backend: run these in backend/
pip install -e ".[dev]"
alembic upgrade head
uvicorn clauseguard.api.main:app --reload --port 8000
python -m clauseguard.worker.main        # in a second terminal

# Frontend: run these in frontend/
npm install
npm run dev
```

This setup accepts PDF files only, because the Word converter runs in Docker Compose. The API
documentation is at http://localhost:8000/docs.

### Project layout

```
backend/     API, worker, contract checks and tests
frontend/    Web app and browser tests
converter/   Word to PDF service
datagen/     Makes synthetic contracts for testing
eval/        Accuracy tests and their results
docs/        Guides and API details
```

### Run the tests

| What | Command |
| :--- | :--- |
| Backend | `cd backend && pytest` |
| Frontend | `cd frontend && npm test` |
| Code style | `ruff check backend` and `cd frontend && npm run lint` |
| Browser | `cd frontend && npx playwright test` |

Backend tests need the database and queue running. They use their own test database, so your data is safe.

Before the browser tests, start the app so that it cannot send real email:

```bash
docker compose -f docker-compose.yml -f docker-compose.e2e.yml up -d --build
```

## How accurate is it?

These are measured results, including the weak ones. The samples are small, and the final test on unseen
real contracts has not been run yet.

| Test | Result |
| :--- | :--- |
| Tampering added to 11 real contracts with outside tools | 94 of 99 changes found |
| The same 11 contracts before any change | 1 flagged, for a real earlier edit |
| Clause labels on 102 unseen contracts | 66% of labels given were right; 63% of the right labels were found |
| Ask, on 46 questions about real contracts | 41 correct, 3 partly correct, 2 wrong |
| Finding a deleted clause in a single file | 29% found, well below the 80% goal |

The tampering checks were improved using those same 11 contracts. The Ask answers were graded by an AI,
not a lawyer, and came before the latest change to Ask. [docs/evaluation.md](docs/evaluation.md) has the full results and methods.

## More documentation

- [Accounts and sign-in API](docs/auth-api.md), [Ask API](docs/ask-api.md) and [Compare API](docs/compare-api.md)
- [Email setup](docs/EMAIL.md)
- [Running a beta](docs/BETA.md)
- [Design style guide](docs/style-guide.md)
- [Why things were built this way](DECISIONS.md)

## Security

Found a security problem? Please tell the maintainer privately. Do not open a public issue.

## License

Aeqi is free software under the [GNU Affero General Public License v3.0](LICENSE) (`AGPL-3.0-only`).

- You may use, study, change and share it, and you may charge for it.
- If you share a changed version, or let people use one over a network, you must offer them its source code under the same license.
- It comes with no warranty.

This license was chosen because Aeqi uses [PyMuPDF](https://pymupdf.readthedocs.io/), which is available under the AGPL or a paid license.

The license does not cover the Aeqi name and logo, other companies' names and logos, or the text of the public contracts used for testing. Libraries and datasets keep their own licenses.
