/**
 * Ask Aeqi (ClauseGuard Module 6) typed client and SSE streaming layer.
 * Grounded contract question answering with verified citations.
 */

import { ApiError } from "./client";

export interface LLMStatusResponse {
  provider: string;
  model: string;
  available: boolean;
  streaming: boolean;
  assistant_name: string;
  persona: string;
  consent_required: boolean;
  consent_text: string;
  consent_notice: string;
  disclaimer: string;
}

export interface AskSuggestion {
  id: string;
  question: string;
  category: "key_terms" | "risks" | "obligations" | "general";
  target_clause_id?: string | null;
}

export interface AskSuggestionsResponse {
  document_id: string;
  suggestions: AskSuggestion[];
}

export interface Citation {
  chunk_id: string;
  clause_id: string;
  heading?: string | null;
  page: number;
  text_snippet: string;
}

export interface AskRequest {
  question: string;
  conversation_id?: string | null;
  stream?: boolean;
  focus_clause_ids?: string[] | null;
}

export interface AskAnswerResponse {
  conversation_id: string;
  message_id: string;
  question: string;
  answer: string;
  citations: Citation[];
  status: "answered" | "insufficient_evidence" | "retrieve_only" | "declined_advice" | "declined_instruction" | "empty_response";
  verification_kind?: "answered" | "abstention" | "declined_advice" | "declined_instruction" | "empty_response" | null;
  token_count?: number | null;
  latency_ms?: number | null;
  hidden_text_excluded?: boolean;
  hidden_content_detected?: boolean;
  verified?: boolean;
  unverified_reasons?: string[];
  masked_count?: number;
  sources_searched?: Citation[];
}

export interface MessageItem {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[] | null;
  token_count?: number | null;
  latency_ms?: number | null;
  created_at: string;
  verified?: boolean;
  unverified_reasons?: string[];
  hidden_text_excluded?: boolean;
  hidden_content_detected?: boolean;
  masked_count?: number;
  status?: string;
  verification_kind?: "answered" | "abstention" | "declined_advice" | "declined_instruction" | "empty_response";
  sources_searched?: Citation[];
}

export interface ConversationListItem {
  id: string;
  document_id: string;
  title?: string | null;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetailResponse {
  id: string;
  document_id: string;
  title?: string | null;
  created_at: string;
  updated_at: string;
  messages: MessageItem[];
}

export interface SSEMetadataEvent {
  conversation_id: string;
  message_id: string;
  hidden_content_detected?: boolean;
}

export interface SSEDoneEvent {
  /** Final answer text with redacted identifiers restored; prefer over concatenated deltas. */
  answer?: string;
  status: "answered" | "insufficient_evidence" | "retrieve_only" | "declined_advice" | "declined_instruction" | "empty_response";
  token_count: number;
  latency_ms: number;
  hidden_text_excluded?: boolean;
  hidden_content_detected?: boolean;
  verification_kind?: "answered" | "abstention" | "declined_advice" | "declined_instruction" | "empty_response";
  verified?: boolean;
  unverified_reasons?: string[];
  masked_count?: number;
  citations?: Citation[];
  sources_searched?: Citation[];
}

export interface StreamAskCallbacks {
  onMetadata?: (meta: SSEMetadataEvent) => void;
  onCitation?: (citation: Citation) => void;
  onDelta?: (text: string) => void;
  onDone?: (done: SSEDoneEvent) => void;
  onError?: (err: Error) => void;
}

export interface StreamAskOptions {
  conversationId?: string | null;
  focus_clause_ids?: string[] | null;
  signal?: AbortSignal;
  baseUrl?: string;
  csrfToken?: string | null;
}

function getCsrfFromCookie(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|;\s*)cg_csrf=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

/**
 * Consumes an SSE stream from POST /v1/documents/{documentId}/ask using fetch + ReadableStream.
 * Handles metadata, keep-alive comments, citations, delta text chunks, and completion.
 */
export async function streamAskQuestion(
  documentId: string,
  question: string,
  callbacks: StreamAskCallbacks,
  options: StreamAskOptions = {}
): Promise<void> {
  const baseUrl = options.baseUrl || "/api";
  const url = `${baseUrl}/v1/documents/${documentId}/ask`;

  const csrfToken = getCsrfFromCookie() || options.csrfToken || "";
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    Accept: "text/event-stream",
  };
  if (csrfToken) {
    headers["X-CSRF-Token"] = csrfToken;
  }
  if (typeof window !== "undefined") {
    headers["Origin"] = window.location.origin;
  }

  let response: Response;
  try {
    response = await fetch(url, {
      method: "POST",
      credentials: "include",
      headers,
      body: JSON.stringify({
        question,
        conversation_id: options.conversationId || undefined,
        focus_clause_ids: options.focus_clause_ids || undefined,
        stream: true,
      }),
      signal: options.signal,
    });
  } catch (err: unknown) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return;
    }
    const msg = err instanceof Error ? err.message : "Failed to connect to assistant service.";
    const networkErr = new ApiError(0, "network_error", msg);
    callbacks.onError?.(networkErr);
    throw networkErr;
  }

  if (!response.ok) {
    let errorDetail = "Failed to process question.";
    let errorCode = `http_${response.status}`;
    let retryAfter: number | undefined;

    const retryHeader = response.headers.get("Retry-After");
    if (retryHeader) {
      const parsed = parseInt(retryHeader, 10);
      if (!isNaN(parsed)) retryAfter = parsed;
    }

    try {
      const errJson = await response.json();
      if (typeof errJson.detail === "string") {
        errorDetail = errJson.detail;
      } else if (errJson.error) {
        errorDetail = errJson.error;
      }
      if (errJson.error) {
        errorCode = errJson.error;
      }
    } catch {
      // ignore json parse error
    }

    if (response.status === 429) {
      errorCode = "rate_limited";
      retryAfter = retryAfter || 60;
    } else if (response.status === 403 && errorCode === "email_not_verified") {
      errorDetail = "Email verification required to use the assistant.";
    } else if (response.status === 401) {
      errorCode = "unauthorized";
      errorDetail = "Session expired. Please sign in again.";
    } else if (response.status === 404) {
      errorCode = "not_found";
      errorDetail = "Contract or conversation not found.";
    }

    const apiErr = new ApiError(response.status, errorCode, errorDetail, undefined, retryAfter);
    callbacks.onError?.(apiErr);
    throw apiErr;
  }

  const reader = response.body?.getReader();
  if (!reader) {
    const err = new Error("ReadableStream not supported by browser environment.");
    callbacks.onError?.(err);
    throw err;
  }

  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const blocks = buffer.split("\n\n");
      buffer = blocks.pop() || "";

      for (const block of blocks) {
        const trimmed = block.trim();
        if (!trimmed || trimmed.startsWith(":")) {
          // Skip comments such as ": keep-alive"
          continue;
        }

        const lines = trimmed.split("\n");
        let eventType = "message";
        let dataStr = "";

        for (const line of lines) {
          if (line.startsWith("event:")) {
            eventType = line.slice(6).trim();
          } else if (line.startsWith("data:")) {
            dataStr = line.slice(5).trim();
          }
        }

        if (!dataStr) continue;

        try {
          const parsed = JSON.parse(dataStr);
          if (eventType === "metadata") {
            callbacks.onMetadata?.(parsed as SSEMetadataEvent);
          } else if (eventType === "citation") {
            callbacks.onCitation?.(parsed as Citation);
          } else if (eventType === "delta") {
            const deltaObj = parsed as { text?: string; delta?: string };
            callbacks.onDelta?.(deltaObj.text ?? deltaObj.delta ?? "");
          } else if (eventType === "done") {
            callbacks.onDone?.(parsed as SSEDoneEvent);
          }
        } catch (parseErr) {
          console.warn("[Ask SSE] Failed to parse SSE data block:", dataStr, parseErr);
        }
      }
    }
  } catch (err: unknown) {
    if (err instanceof DOMException && err.name === "AbortError") {
      // Intentional abort by user
      return;
    }
    const streamErr = err instanceof Error ? err : new Error(String(err));
    callbacks.onError?.(streamErr);
    throw streamErr;
  } finally {
    reader.releaseLock();
  }
}
