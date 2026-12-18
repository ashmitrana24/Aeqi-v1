"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  api,
  ApiError,
  streamAskQuestion,
  type LLMStatusResponse,
  type AskSuggestionsResponse,
  type ConversationListItem,
  type MessageItem,
  type Citation,
  type SSEDoneEvent,
  type SSEMetadataEvent,
} from "@/lib/api";

const CONSENT_ACCEPTED_KEY = "aeqi_consent_accepted";
const CONSENT_DECLINED_KEY = "aeqi_consent_declined";

export function useLlmStatus() {
  return useQuery<LLMStatusResponse>({
    queryKey: ["llm-status"],
    queryFn: () => api.getLlmStatus(),
    staleTime: 5 * 60 * 1000,
  });
}

export function useAskSuggestions(documentId: string) {
  return useQuery<AskSuggestionsResponse>({
    queryKey: ["ask-suggestions", documentId],
    queryFn: () => api.getAskSuggestions(documentId),
    enabled: Boolean(documentId),
    staleTime: 60 * 1000,
  });
}

export function useConversations(documentId: string) {
  return useQuery<ConversationListItem[]>({
    queryKey: ["conversations", documentId],
    queryFn: () => api.listConversations(documentId),
    enabled: Boolean(documentId),
  });
}

export interface StreamingMessageState {
  id?: string;
  role: "assistant";
  content: string;
  citations: Citation[];
  status?: "answered" | "insufficient_evidence" | "retrieve_only" | "declined_advice" | "declined_instruction";
  tokenCount?: number;
  latencyMs?: number;
}

export function useAskChat(documentId: string) {
  const queryClient = useQueryClient();

  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<MessageItem[]>([]);
  const [streamingMessage, setStreamingMessage] = useState<StreamingMessageState | null>(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [rateLimitCountdown, setRateLimitCountdown] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lastCompletedAnswer, setLastCompletedAnswer] = useState<string | null>(null);

  // Consent state backed strictly by sessionStorage per requirement 1.3
  const [consentAccepted, setConsentAccepted] = useState<boolean>(() => {
    if (typeof window === "undefined") return false;
    try {
      return sessionStorage.getItem(CONSENT_ACCEPTED_KEY) === "true";
    } catch {
      return false;
    }
  });

  const [consentDeclined, setConsentDeclined] = useState<boolean>(() => {
    if (typeof window === "undefined") return false;
    try {
      return sessionStorage.getItem(CONSENT_DECLINED_KEY) === "true";
    } catch {
      return false;
    }
  });

  const abortControllerRef = useRef<AbortController | null>(null);
  const activeConversationIdRef = useRef<string | null>(activeConversationId);

  useEffect(() => {
    activeConversationIdRef.current = activeConversationId;
  }, [activeConversationId]);

  // Handle countdown timer for rate limiting
  useEffect(() => {
    if (rateLimitCountdown === null || rateLimitCountdown <= 0) return;
    const timer = setInterval(() => {
      setRateLimitCountdown((prev) => {
        if (prev === null || prev <= 1) {
          clearInterval(timer);
          return null;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [rateLimitCountdown]);

  const acceptConsent = useCallback(() => {
    setConsentAccepted(true);
    setConsentDeclined(false);
    try {
      sessionStorage.setItem(CONSENT_ACCEPTED_KEY, "true");
      sessionStorage.removeItem(CONSENT_DECLINED_KEY);
    } catch {
      // ignore sessionStorage errors
    }
  }, []);

  const declineConsent = useCallback(() => {
    setConsentAccepted(false);
    setConsentDeclined(true);
    try {
      sessionStorage.setItem(CONSENT_DECLINED_KEY, "true");
      sessionStorage.removeItem(CONSENT_ACCEPTED_KEY);
    } catch {
      // ignore sessionStorage errors
    }
  }, []);

  const clearChat = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setActiveConversationId(null);
    setMessages([]);
    setStreamingMessage(null);
    setIsStreaming(false);
    setError(null);
  }, []);

  const selectConversation = useCallback(async (conversationId: string) => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setIsStreaming(false);
    setStreamingMessage(null);
    setError(null);

    try {
      const detail = await api.getConversation(conversationId);
      setActiveConversationId(detail.id);
      setMessages(detail.messages || []);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to load conversation";
      setError(msg);
    }
  }, []);

  const deleteConversationMutation = useMutation({
    mutationFn: (convId: string) => api.deleteConversation(convId),
    onSuccess: (_, convId) => {
      queryClient.invalidateQueries({ queryKey: ["conversations", documentId] });
      if (activeConversationId === convId) {
        clearChat();
      }
    },
  });

  const stopGeneration = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    // Commit whatever has been streamed so far to messages list
    if (streamingMessage && streamingMessage.content.trim()) {
      const abortedMsg: MessageItem = {
        id: streamingMessage.id || `aborted-${Date.now()}`,
        role: "assistant",
        content: streamingMessage.content,
        citations: streamingMessage.citations,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, abortedMsg]);
    }
    setStreamingMessage(null);
    setIsStreaming(false);
  }, [streamingMessage]);

  const askQuestion = useCallback(
    async (questionText: string, options?: { focus_clause_ids?: string[] }) => {
      const trimmed = questionText.trim();
      if (!trimmed || isStreaming) return;

      if (trimmed.length > 1000) {
        setError("Question must be 1,000 characters or fewer.");
        return;
      }

      setError(null);

      // Create optimistic user message
      const userMessageId = `user-${Date.now()}`;
      const userMsg: MessageItem = {
        id: userMessageId,
        role: "user",
        content: trimmed,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, userMsg]);

      // Initialize streaming assistant state
      setIsStreaming(true);
      const initialAssistantState: StreamingMessageState = {
        role: "assistant",
        content: "",
        citations: [],
      };
      setStreamingMessage(initialAssistantState);

      const controller = new AbortController();
      abortControllerRef.current = controller;

      let accumulatedContent = "";
      let accumulatedCitations: Citation[] = [];
      let currentConvId = activeConversationIdRef.current;
      let assistantMsgId: string | undefined;

      try {
        await streamAskQuestion(
          documentId,
          trimmed,
          {
            onMetadata: (meta: SSEMetadataEvent) => {
              if (meta.conversation_id) {
                currentConvId = meta.conversation_id;
                setActiveConversationId(meta.conversation_id);
              }
              if (meta.message_id) {
                assistantMsgId = meta.message_id;
                setStreamingMessage((prev) => (prev ? { ...prev, id: meta.message_id } : null));
              }
            },
            onCitation: (citation: Citation) => {
              accumulatedCitations = [...accumulatedCitations, citation];
              setStreamingMessage((prev) =>
                prev ? { ...prev, citations: accumulatedCitations } : null
              );
            },
            onDelta: (deltaText: string) => {
              accumulatedContent += deltaText;
              setStreamingMessage((prev) =>
                prev ? { ...prev, content: accumulatedContent } : null
              );
            },
            onDone: (done: SSEDoneEvent) => {
              const finalMsg: MessageItem = {
                id: assistantMsgId || `asst-${Date.now()}`,
                role: "assistant",
                content: done.answer ?? accumulatedContent,
                citations: done.citations || accumulatedCitations,
                sources_searched: done.sources_searched || [],
                token_count: done.token_count,
                latency_ms: done.latency_ms,
                created_at: new Date().toISOString(),
                verified: done.verified,
                unverified_reasons: done.unverified_reasons,
                hidden_text_excluded: done.hidden_text_excluded,
                hidden_content_detected: done.hidden_content_detected,
                masked_count: done.masked_count,
                status: done.status,
                verification_kind: done.verification_kind,
              };
              setMessages((prev) => [...prev, finalMsg]);
              setStreamingMessage(null);
              setIsStreaming(false);
              setLastCompletedAnswer(done.answer ?? accumulatedContent);
              abortControllerRef.current = null;

              // Refresh conversation list in sidebar/dropdown
              queryClient.invalidateQueries({ queryKey: ["conversations", documentId] });
            },
            onError: () => {
              // Handled below in catch
            },
          },
          {
            conversationId: currentConvId,
            focus_clause_ids: options?.focus_clause_ids,
            signal: controller.signal,
          }
        );
      } catch (err: unknown) {
        if (err instanceof DOMException && err.name === "AbortError") {
          // Intentional stop
          return;
        }

        setIsStreaming(false);
        setStreamingMessage(null);
        abortControllerRef.current = null;

        if (err instanceof ApiError) {
          if (err.status === 429) {
            const retry = err.retryAfter ? Number(err.retryAfter) : 60;
            setRateLimitCountdown(retry);
            setError(err.message || "Rate limit exceeded. Please wait before asking another question.");
          } else if (err.status === 403) {
            setError("Email verification required. Please verify your email to use Ask Aeqi.");
          } else {
            setError(err.message || "Failed to process question.");
          }
        } else {
          const msg = err instanceof Error ? err.message : "An unexpected error occurred.";
          setError(msg);
        }
      }
    },
    [documentId, isStreaming, queryClient]
  );

  const regenerateAnswer = useCallback(
    async (messageId?: string) => {
      if (isStreaming) return;
      let targetIndex = -1;
      if (messageId) {
        targetIndex = messages.findIndex((m) => m.id === messageId);
      } else {
        targetIndex = messages.length - 1;
      }
      if (targetIndex < 0) return;

      const targetMsg = messages[targetIndex];
      let userQuestion = "";

      if (targetMsg.role === "assistant") {
        for (let i = targetIndex - 1; i >= 0; i--) {
          if (messages[i].role === "user") {
            userQuestion = messages[i].content;
            break;
          }
        }
        setMessages((prev) => prev.filter((_, idx) => idx !== targetIndex));
      } else if (targetMsg.role === "user") {
        userQuestion = targetMsg.content;
      }

      if (userQuestion) {
        await askQuestion(userQuestion);
      }
    },
    [messages, isStreaming, askQuestion]
  );

  return {
    activeConversationId,
    messages,
    streamingMessage,
    isStreaming,
    rateLimitCountdown,
    error,
    consentAccepted,
    consentDeclined,
    acceptConsent,
    declineConsent,
    askQuestion,
    regenerateAnswer,
    stopGeneration,
    clearChat,
    selectConversation,
    lastCompletedAnswer,
    deleteConversation: deleteConversationMutation.mutateAsync,
    isDeletingConversation: deleteConversationMutation.isPending,
  };
}
