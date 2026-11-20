# Document Version Comparison API ("Compare")

This document details the HTTP API for **Module 7: Version Comparison ("Compare")** in Aeqi (internal package `clauseguard`).

---

## 1. Overview & Architecture

The Compare API allows signed-in, verified users to compare two processed versions of a contract (Version A and Version B). The core comparison engine is **purely deterministic and LLM-free**:
- Alignment survives renumbering, moves, and retitlings.
- Pure formatting differences (whitespace, smart quotes, hyphenation, Unicode normalization) produce **zero changes**.
- Change detection flags 10 material kinds (`amount`, `percentage`, `duration_or_number`, `date`, `party_or_defined_term`, `modal_or_negation`, `qualifier_removed_or_added`, `clause_added`, `clause_removed`, `legal_reference`).
- Generic wording modifications with none of these kinds are classified as `other` and not counted toward material changes.
- Findings delta tracks `resolved`, `new`, and `unchanged` forensic and consistency findings.
- Comparisons are cached by `(doc_a_id, doc_b_id, algorithm_version)`.

---

## 2. Authentication, Authorization & Security

1. **Authentication**: All endpoints require an active session belonging to an email-verified user (`get_verified_user`). Unauthenticated requests receive `401 Unauthorized`; unverified requests receive `403 Forbidden`.
2. **CSRF Protection**: All state-changing requests (`POST`, `DELETE`) enforce double-submit CSRF tokens via the `cg_csrf` cookie and `X-CSRF-Token` header.
3. **Multi-Tenant Isolation**: A user may only compare documents they own. Supplying a document ID owned by another user returns `404 Not Found` (never `403`) to prevent document ID enumeration.
4. **Validation**:
   - Supplying the same document ID for both Version A and Version B returns `422 Unprocessable Entity` (`"Cannot compare a document to itself."`).
   - Supplying a document that has not finished analysis returns `409 Conflict` (`"Document has not finished processing."`).
5. **Rate Limiting**: Sliding window per-user rate limit on comparison operations. Exceeding limits returns `429 Too Many Requests` with a `Retry-After` header.
6. **Cascade Deletion**: Deleting a document or user account cascades in PostgreSQL (`ON DELETE CASCADE`) to automatically purge all associated comparison records.

---

## 3. Endpoints

### 3.1 Create or Retrieve Cached Comparison

- **Path**: `POST /api/comparisons` (also accessible at `POST /v1/comparisons`)
- **Headers**:
  - `Cookie: cg_session=...; cg_csrf=...`
  - `X-CSRF-Token: <token>`
- **Request Body**:
  ```json
  {
    "doc_a_id": "893c5d79-2458-45e3-b3c9-0a672727a1c1",
    "doc_b_id": "c138b16e-a2e4-4a6f-b2df-11bc94548074"
  }
  ```
- **Responses**:
  - `200 OK`: Comparison completed (or retrieved from cache).
  - `401 Unauthorized`: Missing or invalid session.
  - `403 Forbidden`: Email address not verified.
  - `404 Not Found`: Either document ID not found or not owned by the user.
  - `409 Conflict`: Either document is still processing (`queued`, `processing`) or failed.
  - `422 Unprocessable Entity`: Same document ID supplied for both A and B.
  - `429 Too Many Requests`: Rate limit exceeded.

#### Example Response
```json
{
  "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "doc_a_id": "893c5d79-2458-45e3-b3c9-0a672727a1c1",
  "doc_b_id": "c138b16e-a2e4-4a6f-b2df-11bc94548074",
  "doc_a_name": "software_services_agreement_clean.pdf",
  "doc_b_name": "software_services_agreement_clean_v2.pdf",
  "status": "completed",
  "algorithm_version": "1.0.0",
  "created_at": "2026-11-20T12:00:00Z",
  "result": {
    "algorithm_version": "1.0.0",
    "too_different": false,
    "counts": {
      "unchanged": 13,
      "modified": 6,
      "added": 0,
      "removed": 0,
      "moved": 0,
      "retitled": 0,
      "material_changes": 6
    },
    "aligned_clauses": [
      {
        "clause_a_id": "4",
        "clause_b_id": "4",
        "status": "modified",
        "moved": false,
        "retitled": false,
        "similarity": 0.975,
        "heading_a": "Fees and Payment Terms",
        "heading_b": "Fees and Payment Terms",
        "type_a": null,
        "type_b": null,
        "diff_segments": [
          {"op": "equal", "text": "invoice shall be paid within"},
          {"op": "delete", "text": "thirty (30)"},
          {"op": "insert", "text": "fifteen (15)"},
          {"op": "equal", "text": "days of the invoice date."}
        ],
        "material_change_ids": ["c1", "c2"]
      }
    ],
    "material_changes": [
      {
        "id": "c1",
        "kind": "duration_or_number",
        "clause_a": "4",
        "clause_b": "4",
        "old": "thirty (30)",
        "new": "fifteen (15)"
      }
    ],
    "findings_delta": {
      "resolved": [],
      "new": [],
      "unchanged": []
    }
  },
  "summary": null
}
```

---

### 3.2 Get Comparison by ID

- **Path**: `GET /api/comparisons/{id}` (also `GET /v1/comparisons/{id}`)
- **Responses**:
  - `200 OK`: Full comparison detail (same structure as above).
  - `404 Not Found`: Comparison not found or owned by another user.

---

### 3.3 List Comparisons (Paginated)

- **Path**: `GET /api/comparisons` (also `GET /v1/comparisons`)
- **Query Parameters**:
  - `limit`: Integer (1–100, default 20)
  - `offset`: Integer (ge 0, default 0)
- **Response `200 OK`**:
  ```json
  {
    "items": [
      {
        "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
        "doc_a_id": "893c5d79-2458-45e3-b3c9-0a672727a1c1",
        "doc_b_id": "c138b16e-a2e4-4a6f-b2df-11bc94548074",
        "doc_a_name": "software_services_agreement_clean.pdf",
        "doc_b_name": "software_services_agreement_clean_v2.pdf",
        "status": "completed",
        "counts": {
          "unchanged": 13,
          "modified": 6,
          "added": 0,
          "removed": 0,
          "moved": 0,
          "retitled": 0,
          "material_changes": 6
        },
        "too_different": false,
        "algorithm_version": "1.0.0",
        "created_at": "2026-11-20T12:00:00Z"
      }
    ],
    "total": 1,
    "limit": 20,
    "offset": 0
  }
  ```

---

### 3.4 Delete Comparison

- **Path**: `DELETE /api/comparisons/{id}` (also `DELETE /v1/comparisons/{id}`)
- **Headers**:
  - `Cookie: cg_session=...; cg_csrf=...`
  - `X-CSRF-Token: <token>`
- **Responses**:
  - `204 No Content`: Successfully deleted.
  - `404 Not Found`: Comparison not found or owned by another user.

---

### 3.5 Explain These Changes (LLM Summary)

- **Path**: `POST /api/comparisons/{id}/summary` (also `POST /v1/comparisons/{id}/summary`)
- **Headers**:
  - `Cookie: cg_session=...; cg_csrf=...`
  - `X-CSRF-Token: <token>`
- **Request Body**:
  ```json
  {
    "consent_granted": true,
    "preferred_provider": null
  }
  ```
- **Responses**:
  - `200 OK`: Summary generated with citations to change IDs (`[c1]`).
  - `200 OK` with `requires_consent: true`: Consent dialog required before calling non-local provider.
  - `404 Not Found`: Comparison not found or owned by another user.
  - `429 Too Many Requests`: Per-user rate limit exceeded.
