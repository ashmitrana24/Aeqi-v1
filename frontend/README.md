# ClauseGuard Unified Web Application & Review Workbench — Module 9

ClauseGuard is an enterprise contract integrity and legal risk analysis platform built with Next.js 16 (App Router), React 19, TypeScript, and Tailwind CSS v4.

This unified application hosts:
1. **Public Marketing & Transparency Experience** (`/`): Architectural blueprint aesthetic with tactile design tokens, interactive scan diagrams, verified evaluation benchmarks matching `README.md`, centralized legal disclaimers, and clear operational boundaries.
2. **Authentication & Session Lifecycle** (`/login`, `/verify-email`, `/forgot-password`, `/reset-password`): Fully accessible auth screens wired to the backend Argon2id session engine, double-submit CSRF protection, exponential lockout, and rate-limit countdowns.
3. **Review Workbench App Shell** (`/app`): Protected contract ingestion dropzone, SHA-256 duplicate upload notification, unverified email action banners, and real-time processing status.
4. **Contract Report Workbench** (`/app/documents/[id]`): Split review workbench pairing continuous PDF rendering with synchronized bounding box highlights, findings, clauses, and key terms.
5. **Account Management & Data Privacy** (`/app/settings`): Self-service password changes, one-click document purge, and typed-confirmation account deletion.

---

## 1. Route Map & Architecture

```
/                             # Public marketing landing page & honesty audit
/privacy                      # Privacy policy and AI consent disclosures
/terms                        # Terms of service and diagnostic disclaimer
/login                        # Unified login & signup with password reason hints
/verify-email                 # Single-use email verification token confirmation
/forgot-password              # Password reset request entrypoint
/reset-password               # Secure password reset with token
/app                          # [Protected] Workbench home & document dropzone
/app/documents/[id]           # [Protected] Interactive split PDF report workbench
/app/settings                 # [Protected] User profile, password, and privacy settings
/api/*                        # Next.js proxy rewrites forwarding to backend API
```

---

## 2. Security & Auth Architecture

- **No LocalStorage Credentials**: Authentication strictly uses HTTP-only `SameSite=Lax` cookies (`cg_session`, `cg_csrf`). Credentials and session tokens are never stored in `localStorage`.
- **First-Party Proxy & CSRF Double-Submit**:
  - Next.js rewrites `/api/:path*` to the internal API (`INTERNAL_API_URL` or `http://localhost:8000`), preserving the client `Origin: http://localhost:3000` header to satisfy backend CORS validation.
  - The typed `ClauseGuardClient` automatically reads the `cg_csrf` cookie and injects the `X-CSRF-Token` header on all mutation requests (`POST`, `PUT`, `PATCH`, `DELETE`).
- **Edge Middleware Gating**:
  - `src/middleware.ts` inspects incoming requests to `/app/*`.
  - Unauthenticated requests are immediately redirected to `/login?next={path}`.
  - Post-login redirects are validated via `sanitizeNextPath` / `isValidNextPath` to prevent open-redirect phishing attacks.
- **Backend Reason Code Mapping**:
  - Backend validation errors map reason codes (`too_short`, `too_long`, `too_common`, `contains_email_or_name`) to user-friendly form hints without leaking proprietary dictionary details.
- **Duplicate PDF Upload Deduplication**:
  - Backend enforces a unique index on `(user_id, file_hash)` and returns HTTP 200 with `{ deduplicated: true, document_id, job_id }`.
  - The upload dropzone renders a non-disruptive inline notification ("You already uploaded this file") with a direct link to the existing document `/app/documents/{document_id}`.

---

## 3. Design Tokens & Styling System

- **Palette**: Warm tactile architectural stone palette (`stone-50` through `stone-950`) combined with crisp blueprint grid patterns (`bg-grid-stone`, `bg-grid-stone-dark`).
- **Typography**: Google Fonts loaded via `next/font`:
  - `Inter`: Primary UI sans-serif.
  - `JetBrains Mono`: Code, terminals, and API schematic annotations.
  - `DM Mono`: Technical data readouts and metadata labels.
- **Zero Heavy GSAP Dependency**: GSAP was replaced with lightweight native CSS keyframe animations and `IntersectionObserver` controllers that respect `prefers-reduced-motion` and automatically pause off-screen to minimize CPU overhead.
- **Strict 390px Mobile View**: Complete layout responsiveness tested across desktop (1440px) and mobile viewports (390px) with zero horizontal overflow (`document.documentElement.scrollWidth <= window.innerWidth`).

---

## 4. Landing Page Honesty & Disclaimers

All marketing copy adheres strictly to empirical evaluation metrics and product realities:
- **Product Name**: **ClauseGuard**.
- **Assistant Name**: **Aeqi** (available in the workbench once signed in; requires explicit user consent before sending contract text to external LLMs).
- **Core Claim**: ClauseGuard *"flags items for human review"* (never claims to "detect fraud" or certify documents as "safe").
- **Verified Benchmark Numbers**: All numbers on the landing page match `README.md` exactly:
  - **100.0%** precision on PDF structure forensics.
  - **100.0%** recall on amount/figure mismatches and date shifts.
  - **85.1%** recall on party swaps.
  - **0.00%** clean false alarm rate on benign commercial contracts.
  - **87.0%** low-band generalization on 100 unseen CUAD agreements.
- **Centralized Disclaimers**: Centralized in `src/lib/constants/disclaimers.ts` and surfaced on `/`, `/privacy`, `/terms`, and `/app`:
  - English language only.
  - Scanned PDF OCR extraction limitations.
  - Non-legal advice advisory notice.
  - 25 MB file upload limit.

---

## 5. Local Development

### 5.1 Installation & Setup
```bash
# Install dependencies
npm install

# Generate TypeScript types from OpenAPI 3.1 specification
npm run gen:api

# Start Next.js development server
npm run dev
```
Open [http://localhost:3000](http://localhost:3000).

### 5.2 Environment Variables
Create a `.env.local` file:
```ini
# Internal backend URL for Next.js SSR and proxy rewrites
INTERNAL_API_URL=http://localhost:8000

# Public API prefix used by browser client (routes via Next.js proxy)
NEXT_PUBLIC_API_URL=/api
```

---

## 6. Testing & Quality Assurance

### 6.1 Unit Tests (Vitest)
```bash
npm test
```
**45 passing unit tests across 7 test suites**:
1. `tests/upload-validation.test.ts`: File size, extension, and MIME type validation.
2. `tests/pdf-coordinates.test.ts`: PDF viewport coordinate transformation math.
3. `tests/components.test.tsx`: Risk badges, gauges, severity pills, and findings.
4. `tests/auth-validation.test.ts`: Open redirect sanitization and password reason code mapping.
5. `tests/api-client.test.ts`: CSRF double-submit injection, 401 redirection, 429 Retry-After parsing, and duplicate upload handling.
6. `tests/duplicate-upload.test.tsx`: Duplicate upload notification and document link component rendering.
7. `tests/ask.test.tsx`: Ask Aeqi SSE event parsing (`metadata`, `citation`, `delta`, `done`), keep-alive comment filtering, rate limit parsing, clean abort handling, character limit enforcing, and conversation clearing.

### 6.2 Linting & Type Checking
```bash
# Run ESLint (React 19 hooks and strict TypeScript rules)
npm run lint

# Run TypeScript compile check
npx tsc --noEmit
```

### 6.3 End-to-End Tests (Playwright)
```bash
npx playwright test
```
Test suites include:
- `e2e/part2-ask-completion.spec.ts`: Part 2.2 comprehensive Ask Aeqi specification covering streaming, citations, unverified warning note, clean abstention, search mode, consent dialog, explain actions from clauses/findings, stop/copy/regenerate/clear, 429 rate limit message, unverified user lockout, multi-user isolation, and Axe accessibility audits in light & dark mode.
- `e2e/ask-flow.spec.ts`: Module 6 Ask Aeqi end-to-end suite (question suggestions, SSE live streaming, citation chips, source disclosure accordions, bi-directional PDF pulse highlight, cross-tab entry points from Clauses and Findings, character limiting, and Stop generation).
- `e2e/phase0-auth-isolation.spec.ts`: Phase 0 comprehensive authentication, session lifecycle, multi-tenant isolation, redirect loop defense, and cookie security audit.
- `e2e/auth-flow.spec.ts`: Landing page presentation, honesty checks, unauthenticated `/app` redirection, open redirect protection, and password policy reason codes.
- `e2e/workbench.spec.ts`: Clean, discrepancy, and edited contract workflows, highlight selection, feedback persistence, duplicate upload handling, and document deletion.
- `e2e/capture-ask-screenshots.spec.ts`: Automated capture of Ask Aeqi desktop light/dark, mobile (390px), and answer with citation chips into `docs/screenshots/`.
- Automated WCAG 2.1 AA accessibility scans via `@axe-core/playwright` across `/`, `/login`, `/verify-email`, `/forgot-password`, `/app`, and `/app/settings` with zero critical violations.
