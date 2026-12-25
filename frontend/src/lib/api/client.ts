/**
 * Typed API Client for ClauseGuard.
 * Uses schema generated from /openapi.json.
 * Handles first-party session cookies, CSRF double-submit token injection,
 * central 401 redirection, and structured API error parsing.
 */

import type { components } from "./schema";

export type UserProfile = components["schemas"]["UserResponse"];
export type InviteOut = components["schemas"]["InviteOut"];
export type FeedbackOut = components["schemas"]["FeedbackOut"];
export type CSRFResponse = components["schemas"]["CSRFResponse"];
export type DocumentListItem = components["schemas"]["DocumentListItem"];
export type PaginatedDocumentsResponse = components["schemas"]["PaginatedDocumentsResponse"];
export type DocumentResponse = components["schemas"]["DocumentResponse"];
export type DocumentDetail = DocumentResponse;
export type RiskSummary = components["schemas"]["RiskSummary"];
export type ClauseRiskSummary = components["schemas"]["ClauseRiskSummary"];
export type ClauseRiskItem = components["schemas"]["ClauseRiskItem"];
export type TopReason = components["schemas"]["TopReason"];
export type FindingResponse = components["schemas"]["FindingResponse"];
export type FindingHighlightItem = components["schemas"]["FindingHighlightItem"];
export type FindingFeedbackItem = components["schemas"]["FindingFeedbackItem"];
export type JobStatusResponse = components["schemas"]["JobStatusResponse"];
export type JobStageItem = components["schemas"]["JobStageItem"];
export type ClauseResponse = components["schemas"]["ClauseResponse"];
export type DocumentAttributesResponse = components["schemas"]["DocumentAttributesResponse"];
export type FindingTypeInfo = components["schemas"]["FindingTypeInfo"];

export interface UploadResult {
  document_id: string;
  job_id: string;
  sha256?: string;
  status?: string;
  deduplicated?: boolean;
}

export class ApiError extends Error {
  status: number;
  error: string;
  detail: string;
  reason?: string;
  retryAfter?: number;
  data?: unknown;

  constructor(
    status: number,
    error: string,
    detail: string,
    reason?: string,
    retryAfter?: number,
    data?: unknown
  ) {
    super(detail || error);
    this.name = "ApiError";
    this.status = status;
    this.error = error;
    this.detail = detail;
    this.reason = reason;
    this.retryAfter = retryAfter;
    this.data = data;
  }
}

function getCsrfFromCookie(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|;\s*)cg_csrf=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

export class AeqiClient {
  private baseUrl: string;
  private csrfToken: string | null = null;
  public onUnauthorized?: () => void;

  constructor(baseUrl?: string) {
    if (baseUrl !== undefined) {
      this.baseUrl = baseUrl.replace(/\/$/, "");
    } else if (typeof window !== "undefined") {
      // In the browser, route through the Next.js /api rewrite proxy on the same origin
      // unless NEXT_PUBLIC_API_URL is explicitly set to an absolute URL
      const envUrl = process.env.NEXT_PUBLIC_API_URL;
      this.baseUrl = envUrl && envUrl.startsWith("http") ? envUrl.replace(/\/$/, "") : "/api";
    } else {
      this.baseUrl = (process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");
    }
  }

  /** Read or refresh the CSRF token */
  public async getCsrfToken(): Promise<string | null> {
    const cookieToken = getCsrfFromCookie();
    if (cookieToken) {
      this.csrfToken = cookieToken;
      return cookieToken;
    }

    try {
      const res = await fetch(`${this.baseUrl}/v1/auth/csrf`, {
        method: "GET",
        credentials: "include",
      });
      if (res.ok) {
        const data: CSRFResponse = await res.json();
        this.csrfToken = data.csrf_token || null;
        return this.csrfToken;
      }
    } catch {
      // ignore
    }
    return this.csrfToken;
  }

  /** Main typed request executor */
  public async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const method = (options.method || "GET").toUpperCase();
    const headers = new Headers(options.headers || {});

    // Always include credentials for first-party session & CSRF cookies
    options.credentials = "include";

    // Inject CSRF header & Origin for state-changing methods
    if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
      let token = getCsrfFromCookie() || this.csrfToken;
      if (!token) {
        token = await this.getCsrfToken();
      } else {
        this.csrfToken = token;
      }
      if (token) {
        headers.set("X-CSRF-Token", token);
      }
      if (typeof window !== "undefined") {
        headers.set("Origin", window.location.origin);
      }
    }

    if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
      headers.set("Content-Type", "application/json");
    }
    if (!headers.has("Accept")) {
      headers.set("Accept", "application/json");
    }

    options.headers = headers;

    let response: Response;
    try {
      response = await fetch(`${this.baseUrl}${endpoint}`, options);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Network error";
      throw new ApiError(0, "network_error", `Network request failed: ${msg}`);
    }

    // Central 401 Unauthorized handling
    if (response.status === 401) {
      this.onUnauthorized?.();
      if (typeof window !== "undefined") {
        const publicRoutes = [
          "/login",
          "/signup",
          "/forgot-password",
          "/reset-password",
          "/verify-email",
          "/privacy",
          "/terms",
        ];
        const isPublic =
          window.location.pathname === "/" ||
          publicRoutes.some((route) => window.location.pathname.startsWith(route));

        if (!isPublic) {
          const next = encodeURIComponent(window.location.pathname + window.location.search);
          window.location.href = `/login?next=${next}`;
        }
      }
      let errPayload: Record<string, unknown> = {};
      try {
        errPayload = await response.json();
      } catch {
        // ignore
      }
      throw new ApiError(
        401,
        (errPayload.error as string) || "unauthorized",
        (errPayload.detail as string) || "Unauthorized",
        errPayload.reason as string | undefined,
        undefined,
        errPayload
      );
    }

    if (!response.ok) {
      let errPayload: Record<string, unknown> = {};
      let detail = `Request failed with status ${response.status}`;
      let error = "request_failed";
      let reason: string | undefined = undefined;

      try {
        errPayload = await response.json();
        if (errPayload && typeof errPayload === "object") {
          error = (errPayload.error as string) || error;
          detail = typeof errPayload.detail === "string" ? errPayload.detail : JSON.stringify(errPayload.detail || error);
          reason = errPayload.reason as string | undefined;
        }
      } catch {
        // Non-JSON error response
      }

      const retryAfterHeader = response.headers.get("Retry-After");
      const retryAfter = retryAfterHeader ? parseInt(retryAfterHeader, 10) : undefined;

      throw new ApiError(response.status, error, detail, reason, retryAfter, errPayload);
    }

    if (response.status === 204) {
      return null as unknown as T;
    }

    return response.json() as Promise<T>;
  }

  // -------------------------------------------------------------------------
  // Authentication Endpoints
  // -------------------------------------------------------------------------

  public async signup(data: { email: string; password: string; full_name?: string; invite_code?: string }): Promise<{ message: string; user?: UserProfile }> {
    return this.request("/v1/auth/signup", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  public async login(data: { email: string; password: string; remember_me?: boolean }): Promise<{ user: UserProfile; csrf_token?: string }> {
    const res = await this.request<{ user: UserProfile; csrf_token?: string }>("/v1/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    });
    this.csrfToken = res.csrf_token || getCsrfFromCookie();
    return res;
  }

  public async logout(): Promise<{ message: string }> {
    const res = await this.request<{ message: string }>("/v1/auth/logout", {
      method: "POST",
    });
    this.csrfToken = null;
    return res;
  }

  public async getCurrentUser(): Promise<UserProfile> {
    return this.request<UserProfile>("/v1/auth/me");
  }

  public async sendFeedback(message: string, page: string): Promise<{ message: string }> {
    return this.request("/v1/feedback", { method: "POST", body: JSON.stringify({ message, page }) });
  }

  // --- Admin (404 for non-admins) ---
  public async adminListInvites(): Promise<InviteOut[]> {
    return this.request<InviteOut[]>("/v1/admin/invites");
  }

  public async adminCreateInvite(max_uses: number, expires_in_days: number | null): Promise<InviteOut> {
    return this.request<InviteOut>("/v1/admin/invites", {
      method: "POST",
      body: JSON.stringify({ max_uses, expires_in_days }),
    });
  }

  public async adminListFeedback(): Promise<FeedbackOut[]> {
    return this.request<FeedbackOut[]>("/v1/admin/feedback");
  }

  /** Plain link target: the browser sends the session cookie and downloads the file. */
  public get feedbackCsvUrl(): string {
    return `${this.baseUrl}/v1/admin/feedback.csv`;
  }

  public async getMe(): Promise<UserProfile> {
    return this.getCurrentUser();
  }

  public async verifyEmail(token: string): Promise<{ message: string }> {
    return this.request("/v1/auth/verify-email", {
      method: "POST",
      body: JSON.stringify({ token }),
    });
  }

  public async resendVerification(email: string): Promise<{ message: string }> {
    return this.request("/v1/auth/resend-verification", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  }

  public async requestPasswordReset(email: string): Promise<{ message: string }> {
    return this.request("/v1/auth/request-password-reset", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  }

  public async resetPassword(data: { token: string; new_password: string }): Promise<{ message: string }> {
    return this.request("/v1/auth/reset-password", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  public async changePassword(data: { current_password: string; new_password: string }): Promise<{ message: string }> {
    return this.request("/v1/auth/change-password", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  /** Sign out every other device; returns how many sessions were revoked. */
  public async revokeOtherSessions(): Promise<{ revoked: number }> {
    return this.request("/v1/auth/sessions/revoke-others", { method: "POST" });
  }

  public async deleteAccount(password: string): Promise<{ message: string }> {
    return this.request("/v1/auth/account", {
      method: "DELETE",
      body: JSON.stringify({ password }),
    });
  }

  // -------------------------------------------------------------------------
  // Document Workbench Endpoints
  // -------------------------------------------------------------------------

  public async getDocuments(params?: { limit?: number; offset?: number; status?: string }): Promise<PaginatedDocumentsResponse> {
    const query = new URLSearchParams();
    if (params?.limit !== undefined) query.set("limit", String(params.limit));
    if (params?.offset !== undefined) query.set("offset", String(params.offset));
    if (params?.status) query.set("status", params.status);
    const qs = query.toString() ? `?${query.toString()}` : "";
    return this.request(`/v1/documents${qs}`);
  }

  public async getDocument(id: string): Promise<DocumentDetail> {
    return this.request(`/v1/documents/${id}`);
  }

  public async getDocumentRisk(id: string): Promise<RiskSummary> {
    return this.request(`/v1/documents/${id}/risk`);
  }

  public async getDocumentClauseRisk(id: string): Promise<ClauseRiskSummary> {
    return this.request(`/v1/documents/${id}/clause-risk`);
  }

  public async getDocumentFindings(id: string): Promise<{ items: FindingResponse[]; total: number }> {
    return this.request(`/v1/documents/${id}/findings`);
  }

  public async getDocumentClauses(id: string): Promise<{ items: ClauseResponse[]; total: number }> {
    return this.request(`/v1/documents/${id}/clauses`);
  }

  public async getDocumentAttributes(id: string): Promise<DocumentAttributesResponse> {
    return this.request(`/v1/documents/${id}/attributes`);
  }

  public async getJob(jobId: string): Promise<JobStatusResponse> {
    return this.request(`/v1/jobs/${jobId}`);
  }

  public async getFindingTypes(): Promise<{ items: FindingTypeInfo[]; total: number }> {
    return this.request("/v1/finding-types");
  }

  public async uploadDocument(file: File): Promise<UploadResult> {
    const formData = new FormData();
    formData.append("file", file);

    return this.request<UploadResult>("/v1/documents", {
      method: "POST",
      body: formData,
    });
  }

  public async deleteDocument(id: string): Promise<boolean> {
    await this.request(`/v1/documents/${id}`, {
      method: "DELETE",
    });
    return true;
  }

  public async deleteAllDocuments(): Promise<boolean> {
    await this.request("/v1/documents?confirm=true", {
      method: "DELETE",
    });
    return true;
  }

  public async setFindingFeedback(
    findingId: string,
    verdict: "confirmed" | "dismissed",
    note?: string
  ): Promise<FindingFeedbackItem> {
    return this.request(`/v1/findings/${findingId}/feedback`, {
      method: "POST",
      body: JSON.stringify({ verdict, note: note || null }),
    });
  }

  public async deleteFindingFeedback(findingId: string): Promise<boolean> {
    await this.request(`/v1/findings/${findingId}/feedback`, {
      method: "DELETE",
    });
    return true;
  }

  // --- Ask Aeqi (Module 6) ---
  public async getLlmStatus(): Promise<import("./ask").LLMStatusResponse> {
    return this.request<import("./ask").LLMStatusResponse>("/v1/llm/status");
  }

  public async getAskSuggestions(documentId: string): Promise<import("./ask").AskSuggestionsResponse> {
    return this.request<import("./ask").AskSuggestionsResponse>(`/v1/documents/${documentId}/ask/suggestions`);
  }

  public async listConversations(documentId: string): Promise<import("./ask").ConversationListItem[]> {
    return this.request<import("./ask").ConversationListItem[]>(`/v1/documents/${documentId}/conversations`);
  }

  public async getConversation(conversationId: string): Promise<import("./ask").ConversationDetailResponse> {
    return this.request<import("./ask").ConversationDetailResponse>(`/v1/conversations/${conversationId}`);
  }

  public async deleteConversation(conversationId: string): Promise<boolean> {
    await this.request(`/v1/conversations/${conversationId}`, {
      method: "DELETE",
    });
    return true;
  }

  public async askQuestion(
    documentId: string,
    req: import("./ask").AskRequest
  ): Promise<import("./ask").AskAnswerResponse> {
    return this.request<import("./ask").AskAnswerResponse>(`/v1/documents/${documentId}/ask`, {
      method: "POST",
      body: JSON.stringify(req),
    });
  }

  public getPdfFileUrl(id: string): string {
    return `${this.baseUrl}/v1/documents/${id}/file`;
  }

  /** Plain link target: the browser sends the session cookie and downloads the PDF. */
  public getReportUrl(id: string): string {
    return `${this.baseUrl}/v1/documents/${id}/report`;
  }

  // --- Document Comparison (Module 7) ---
  public async createComparison(
    docAId: string,
    docBId: string
  ): Promise<import("./compare").ComparisonDetailResponse> {
    return this.request<import("./compare").ComparisonDetailResponse>("/api/comparisons", {
      method: "POST",
      body: JSON.stringify({ doc_a_id: docAId, doc_b_id: docBId }),
    });
  }

  public async getComparison(
    id: string
  ): Promise<import("./compare").ComparisonDetailResponse> {
    return this.request<import("./compare").ComparisonDetailResponse>(`/api/comparisons/${id}`);
  }

  public async listComparisons(
    limit = 20,
    offset = 0
  ): Promise<import("./compare").PaginatedComparisonsResponse> {
    return this.request<import("./compare").PaginatedComparisonsResponse>(
      `/api/comparisons?limit=${limit}&offset=${offset}`
    );
  }

  public async deleteComparison(id: string): Promise<boolean> {
    await this.request(`/api/comparisons/${id}`, {
      method: "DELETE",
    });
    return true;
  }

  public async explainComparisonSummary(
    id: string,
    req: import("./compare").ExplainSummaryRequest
  ): Promise<import("./compare").ExplainSummaryResponse> {
    return this.request<import("./compare").ExplainSummaryResponse>(
      `/api/comparisons/${id}/summary`,
      {
        method: "POST",
        body: JSON.stringify(req),
      }
    );
  }
}

export const api = new AeqiClient();

export * from "./ask";
export * from "./compare";


