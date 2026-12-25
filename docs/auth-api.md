# ClauseGuard Authentication & User Isolation API Specification

This document specifies the complete REST API for Authentication, Session Management, and Multi-Tenant User Isolation in **ClauseGuard**.

This specification is designed for frontend developers building modern Next.js / React client applications in a separate repository.

---

## 1. Overview & Security Architecture

ClauseGuard implements a defence-in-depth security model designed specifically for sensitive legal contracts:

### Core Security Principles
1. **Server-Side Sessions**: Stateless JWTs are deliberately rejected in favor of revocable server-side sessions stored in PostgreSQL. Session tokens are 32 cryptographically secure random bytes generated via `secrets.token_urlsafe(32)`. The database stores only the SHA-256 hash of the token.
2. **Session Expiry**: Sessions use a **14-day sliding expiration** (refreshed on active authenticated requests) clamped by a **30-day absolute expiration cap** from creation.
3. **Argon2id Password Hashing**: Passwords are hashed using the OWASP-recommended Argon2id algorithm (`m=65536` [64 MiB], `t=3`, `p=4`). An optional server-side HMAC-SHA256 pepper (`AUTH_PEPPER`) provides defense against offline cracking even if database dumps are compromised.
4. **Password Blacklist & Validation**: Passwords must be between 12 and 128 characters, cannot match the user's email address or full name, and are checked against a compiled list of top 10,000 common and compromised passwords.
5. **Double-Submit CSRF Defense**: All mutating requests (`POST`, `PUT`, `PATCH`, `DELETE`) require both:
   - A `cg_csrf` cookie set by the server.
   - An `X-CSRF-Token` HTTP header matching the cookie value.
   - An `Origin` header matching an entry in `CORS_ALLOWED_ORIGINS`.
6. **Strict 404 Isolation Policy**: All document, finding, job, clause, page, and conversation endpoints return `404 Not Found` if a resource is requested by anyone other than its owning user. `403 Forbidden` is never returned for unowned resource IDs to prevent resource existence enumeration.
7. **Timing-Attack Resistance**: When a login is attempted for an unregistered email, the server computes a dummy Argon2id hash to ensure constant-time response profiles, eliminating username enumeration.
8. **Rate Limiting & Lockout**: Redis tracks failed attempts and enforces exponential backoff lockout up to 1 hour for abusive credentials.

---

## 2. Cookie Specifications

| Cookie Name | Scope | HttpOnly | Secure | SameSite | Max-Age | Description |
|---|---|---|---|---|---|---|
| `cg_session` | `/` | **Yes** | Yes (in prod) | `Lax` | 1,209,600s (14 days) | Encrypted/hashed session credential. Never accessible to JavaScript. |
| `cg_csrf` | `/` | **No** | Yes (in prod) | `Lax` | 1,209,600s (14 days) | Anti-CSRF token readable by frontend code to mirror into the `X-CSRF-Token` header. |

> **Note**: Both cookies are cleared with `Max-Age: 0` on logout or account deletion.

---

## 3. Authentication Endpoints

| Method | Endpoint | Auth Required | Description |
|---|---|---|---|
| `GET` | `/v1/auth/csrf` | Public | Obtain a fresh CSRF token and set the `cg_csrf` cookie. |
| `POST` | `/v1/auth/signup` | Public | Register a new user account and dispatch verification email. |
| `POST` | `/v1/auth/login` | Public | Authenticate with email/password and establish server session. |
| `POST` | `/v1/auth/logout` | Session | Revoke current server session and expire auth cookies. |
| `GET` | `/v1/auth/me` | Session | Retrieve current authenticated user profile and verification status. |
| `POST` | `/v1/auth/verify-email` | Public | Verify email address using 32-byte token from email link. |
| `POST` | `/v1/auth/resend-verification` | Public | Resend email verification link (rate limited: 5/hr). |
| `POST` | `/v1/auth/request-password-reset` | Public | Request password reset email (rate limited: 5/hr). Always returns 200. |
| `POST` | `/v1/auth/reset-password` | Public | Set new password using token received via email. |
| `POST` | `/v1/auth/change-password` | Session | Change password for logged-in user and revoke all other sessions. |
| `DELETE` | `/v1/auth/account` | Session | Delete user account, cascade all data, and clear storage. |

---

## 4. Endpoint Specifications

### 4.1 `GET /v1/auth/csrf`
Fetches a new CSRF token for the frontend application. Sets the `cg_csrf` cookie.

#### Response (`200 OK`)
```json
{
  "csrf_token": "8f4a1c6e9b2d3f7a1e0c4b8d5a2f6e9b"
}
```

---

### 4.2 `POST /v1/auth/signup`
Creates a new user. If `AUTH_REQUIRE_EMAIL_VERIFICATION=true`, sends a verification link. Automatically logs in the user and sets `cg_session` and `cg_csrf` cookies.

#### Request Body
```json
{
  "email": "counsel@example.com",
  "password": "StrongPassword123!",
  "full_name": "Jane Doe"
}
```

#### Response (`200 OK`)
```json
{
  "user": {
    "id": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
    "email": "counsel@example.com",
    "full_name": "Jane Doe",
    "email_verified": false,
    "created_at": "2026-10-20T03:00:00+00:00"
  },
  "message": "Account created. Please check your email to verify your address."
}
```

#### Errors
- `400 Bad Request`: `invalid_email` (Invalid or malformed email address).
- `400 Bad Request`: `weak_password` (Password violates policy; contains `reason`: `too_short`, `too_long`, `too_common`, or `contains_email_or_name`).
- `409 Conflict`: `email_already_registered` (An account with this email already exists).
- `429 Too Many Requests`: `rate_limited` (>10 signups/hr from IP).

---

### 4.3 `POST /v1/auth/login`
Authenticates user credentials. On success, creates a session in Postgres and sets `cg_session` and `cg_csrf` cookies.

#### Request Body
```json
{
  "email": "counsel@example.com",
  "password": "StrongPassword123!"
}
```

#### Response (`200 OK`)
```json
{
  "user": {
    "id": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
    "email": "counsel@example.com",
    "full_name": "Jane Doe",
    "email_verified": true,
    "created_at": "2026-10-20T03:00:00+00:00"
  },
  "csrf_token": "8f4a1c6e9b2d3f7a1e0c4b8d5a2f6e9b"
}
```

#### Errors
- `401 Unauthorized`: `invalid_credentials` ("Invalid email or password.").
- `429 Too Many Requests`: `account_locked` (Rate-limited due to repeated failed logins; includes `Retry-After` header).

---

### 4.4 `POST /v1/auth/logout`
Revokes the current server session and expires both `cg_session` and `cg_csrf` cookies.

#### Request Headers
- `X-CSRF-Token`: `<token>`

#### Response (`200 OK`)
```json
{
  "message": "Logged out successfully"
}
```

---

### 4.5 `GET /v1/auth/me`
Returns profile and verification status of current session user.

#### Response (`200 OK`)
```json
{
  "id": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
  "email": "counsel@example.com",
  "full_name": "Jane Doe",
  "email_verified": true,
  "created_at": "2026-10-20T03:00:00+00:00"
}
```

#### Errors
- `401 Unauthorized`: `unauthorized` (Invalid or expired session).

---

### 4.6 `POST /v1/auth/verify-email`
Verifies user email via the single-use token sent in the verification email.

#### Request Body
```json
{
  "token": "raw_32_byte_token_from_url_param"
}
```

#### Response (`200 OK`)
```json
{
  "message": "Email verified successfully"
}
```

#### Errors
- `400 Bad Request`: `invalid_or_expired_token`.

---

### 4.7 `POST /v1/auth/resend-verification`
Dispatches a new email verification token. Rate limited to 5 requests per hour.

#### Request Body
```json
{
  "email": "counsel@example.com"
}
```

#### Response (`200 OK`)
```json
{
  "message": "If an unverified account exists for that email, a verification link has been sent."
}
```

---

### 4.8 `POST /v1/auth/request-password-reset`
Initiates password reset flow. Always returns 200 generic response to prevent email enumeration.

#### Request Body
```json
{
  "email": "counsel@example.com"
}
```

#### Response (`200 OK`)
```json
{
  "message": "If an account exists for that email, a password reset link has been sent."
}
```

---

### 4.9 `POST /v1/auth/reset-password`
Completes password reset using token and invalidates all existing sessions for the user.

#### Request Body
```json
{
  "token": "raw_32_byte_token_from_url_param",
  "new_password": "NewStrongPassword456!"
}
```

#### Response (`200 OK`)
```json
{
  "message": "Password reset successfully. Please log in with your new password."
}
```

---

### 4.10 `POST /v1/auth/change-password`
Changes password for the currently logged-in user. Re-authenticates old password and revokes all other concurrent sessions.

#### Request Body
```json
{
  "current_password": "OldPassword123!",
  "new_password": "NewStrongPassword456!"
}
```

#### Response (`200 OK`)
```json
{
  "message": "Password updated successfully"
}
```

---

### 4.11 `DELETE /v1/auth/account`
Permanently deletes user account, cascade-deletes all associated contracts, findings, analyses, and messages, and releases reference-counted file storage.

#### Request Body
```json
{
  "password": "StrongPassword123!"
}
```

#### Response (`200 OK`)
```json
{
  "message": "Account and all associated data deleted successfully"
}
```

---

## 5. TypeScript Definitions

```typescript
export interface UserProfile {
  id: string;
  email: string;
  full_name: string | null;
  email_verified: boolean;
  created_at: string;
}

export interface CSRFResponse {
  csrf_token: string;
}

export interface AuthResponse {
  user: UserProfile;
  csrf_token?: string;
  message?: string;
}

export interface MessageResponse {
  message: string;
}

export interface ApiError {
  error: string;
  detail: string | Record<string, unknown>;
  reason?: string;
}
```

---

## 6. TypeScript Client Example

```typescript
class ClauseGuardClient {
  private baseUrl: string;
  private csrfToken: string | null = null;

  constructor(baseUrl: string = "http://localhost:8000") {
    this.baseUrl = baseUrl;
  }

  /** Initialize CSRF token on app startup */
  public async init(): Promise<void> {
    const res = await fetch(`${this.baseUrl}/v1/auth/csrf`, {
      credentials: "include",
    });
    if (res.ok) {
      const data: CSRFResponse = await res.json();
      this.csrfToken = data.csrf_token;
    }
  }

  /** Core request wrapper handling CSRF, credentials, and error redirection */
  public async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const method = (options.method || "GET").toUpperCase();
    const headers = new Headers(options.headers || {});

    // Ensure credentials: include for session cookies
    options.credentials = "include";

    // Inject CSRF header for mutating HTTP verbs
    if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
      if (!this.csrfToken) {
        await this.init();
      }
      if (this.csrfToken) {
        headers.set("X-CSRF-Token", this.csrfToken);
      }
      headers.set("Origin", window.location.origin);
    }

    if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
      headers.set("Content-Type", "application/json");
    }
    options.headers = headers;

    const response = await fetch(`${this.baseUrl}${endpoint}`, options);

    if (response.status === 401) {
      // Session expired or unauthenticated -> redirect to login
      window.location.href = "/login";
      throw new Error("Unauthorized");
    }

    if (response.status === 403) {
      const errData = await response.json().catch(() => ({}));
      if (errData.error === "email_not_verified") {
        window.location.href = "/verify-email-notice";
        throw new Error("Email verification required");
      }
      throw new Error(errData.detail || "Forbidden");
    }

    if (!response.ok) {
      const err: ApiError = await response.json();
      throw new Error(typeof err.detail === "string" ? err.detail : err.error);
    }

    if (response.status === 204) {
      return {} as T;
    }

    return response.json();
  }

  // Example API methods
  public async getCurrentUser(): Promise<UserProfile> {
    return this.request<UserProfile>("/v1/auth/me");
  }

  public async uploadContract(file: File): Promise<{ document_id: string; job_id: string }> {
    const form = new FormData();
    form.append("file", file);
    return this.request("/v1/documents", {
      method: "POST",
      body: form,
    });
  }
}

export const api = new ClauseGuardClient();
```

---

## 7. Error Codes Reference

All API error responses follow the standard format:
```json
{
  "error": "<error_code>",
  "detail": "<human-readable message>",
  "reason": "<optional_reason_code>"
}
```

The table below lists all standard error codes across authentication, security, and document operations:

| Error Code | HTTP Status | Reason Code(s) | Description |
|---|---|---|---|
| `weak_password` | 400 | `too_short`, `too_long`, `too_common`, `contains_email_or_name` | Password violates validation constraints (12-128 chars, not common, no email/name). |
| `invalid_email` | 400 | — | Email string is missing, invalid format, or malformed. |
| `invalid_or_expired_token` | 400 | — | Verification or password reset token is expired, invalid, or already used. |
| `invalid_credentials` | 401 / 400 | — | Incorrect email/password at login (401) or incorrect current password at change (400). |
| `unauthorized` | 401 | — | Missing, invalid, or expired session cookie. |
| `csrf_failed` | 403 | — | Request Origin missing/disallowed, or CSRF token header/cookie missing or mismatched. |
| `email_not_verified` | 403 | — | Action requires verified email address when verification requirement is active. |
| `user_not_found` | 404 | — | User account associated with token was deleted or does not exist. |
| `not_found` | 404 | — | Resource (document, analysis, conversation, finding) does not exist or belongs to another user. |
| `email_already_registered` | 409 | — | Attempted signup with an email address already registered in the system. |
| `file_too_large` | 413 | — | Uploaded document file exceeds configured `MAX_UPLOAD_BYTES` (25MB). |
| `invalid_pdf` | 422 | — | Uploaded PDF cannot be opened or parsed by PyMuPDF. |
| `encrypted_pdf` | 422 | — | Uploaded PDF is password-protected or encrypted. |
| `unsupported_word_file` | 422 | — | Uploaded Word file is password-protected or in the old `.doc` format. |
| `invalid_docx` | 422 | — | Uploaded Word file is damaged and cannot be opened. |
| `docx_too_large` | 422 | — | Uploaded Word file unpacks to an unusually large size. |
| `docx_has_macros` | 422 | — | Uploaded Word file contains macros. |
| `not_a_contract_file` | 422 | — | Uploaded file is a ZIP-based file but not a Word document. |
| `too_many_pages` | 422 | — | Uploaded PDF exceeds configured maximum page count limit (`MAX_PAGES`). |
| `rate_limited` | 429 | — | Rate limit exceeded (signup IP limit, resend-verification, reset request, or Ask per-user/doc). |
| `account_locked` | 429 | — | Account locked due to repeated failed logins (includes `Retry-After` header). |

