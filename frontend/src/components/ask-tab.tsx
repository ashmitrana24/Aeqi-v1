"use client";

import React, { useState, useRef, useEffect } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import {
  Sparkles,
  Square,
  Plus,
  Trash2,
  AlertCircle,
  AlertTriangle,
  ShieldCheck,
  FileText,
  Clock,
  ArrowUp,
  Bot,
  Copy,
  Check,
  RotateCcw,
  X,
  ChevronDown,
} from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import {
  api,
  type Citation,
} from "@/lib/api";
import {
  useLlmStatus,
  useAskSuggestions,
  useConversations,
  useAskChat,
} from "@/lib/hooks/use-ask";

interface ExternalAskPayload {
  question: string;
  focus_clause_ids?: string[];
}

interface AskTabProps {
  documentId: string;
  onSelectCitation: (citation: Citation) => void;
  externalPrompt?: ExternalAskPayload | string | null;
  onClearExternalPrompt?: () => void;
}

/**
 * Builds citation chips ONLY from clause IDs present in the sources/citation events of that answer.
 * Text like [1] that is not a known ID remains plain text.
 * Chips are labelled "Clause <number or heading> · p<page>" with the number in font-mono.
 * Clause 0 / preamble is labelled "Preamble · p<page>".
 * STRICTLY NO MARKDOWN PARSING.
 */
export function renderAnswerTextWithCitations(
  text: string,
  citations: Citation[] = [],
  onSelectCitation: (citation: Citation) => void
): React.ReactNode {
  if (!text) return null;
  if (!citations || citations.length === 0) return text;

  // Build a lookup map of known clause IDs and chunk IDs strictly from this answer's citations
  const knownMap = new Map<string, Citation>();
  for (const c of citations) {
    if (c.clause_id !== undefined && c.clause_id !== null && String(c.clause_id).trim()) {
      knownMap.set(String(c.clause_id).trim().toLowerCase(), c);
    }
    if (c.chunk_id !== undefined && c.chunk_id !== null && String(c.chunk_id).trim()) {
      knownMap.set(String(c.chunk_id).trim().toLowerCase(), c);
    }
  }

  // Regex matching bracketed tokens like [3], [3.1], [Clause 3.1], [c1.w0]
  const pattern = /\[(?:Clause\s+|§\s*)?([a-zA-Z0-9_.-]+)\]/g;
  const lines = text.split("\n");

  return lines.map((line, lIdx) => {
    // "Calculated:" sentences must not carry clause citation chips
    if (/^\s*calculated\s*:/i.test(line)) {
      return (
        <React.Fragment key={lIdx}>
          {line}
          {lIdx < lines.length - 1 && "\n"}
        </React.Fragment>
      );
    }

    const parts: React.ReactNode[] = [];
    let lastIndex = 0;
    let match: RegExpExecArray | null;
    pattern.lastIndex = 0;

    while ((match = pattern.exec(line)) !== null) {
      const matchStart = match.index;
      const matchEnd = pattern.lastIndex;
      const rawRef = match[1].trim().toLowerCase();

      // Check if rawRef strictly matches a known clause id or chunk id
      const matchedCitation = knownMap.get(rawRef);

      if (matchedCitation) {
        if (matchStart > lastIndex) {
          parts.push(line.slice(lastIndex, matchStart));
        }

        const isPreamble =
          String(matchedCitation.clause_id).trim() === "0" ||
          matchedCitation.heading?.toLowerCase().includes("preamble");

        const chipText = isPreamble
          ? `Preamble · p${matchedCitation.page}`
          : `Clause ${matchedCitation.clause_id || matchedCitation.heading} · p${matchedCitation.page}`;

        const labelNode = isPreamble ? (
          <span>Preamble · p{matchedCitation.page}</span>
        ) : (
          <span>
            Clause <span className="font-mono">{matchedCitation.clause_id || matchedCitation.heading}</span> · p{matchedCitation.page}
          </span>
        );

        parts.push(
          <button
            key={`chip-${lIdx}-${matchStart}-${rawRef}`}
            type="button"
            onClick={() => onSelectCitation(matchedCitation)}
            title={`Jump to Page ${matchedCitation.page}${matchedCitation.heading ? ` (${matchedCitation.heading})` : ""}`}
            aria-label={chipText}
            className="mx-0.5 inline-flex items-center gap-1 rounded-xs bg-[var(--accent-subtle)] px-2 py-0.5 text-[11px] text-[var(--accent)] border border-[var(--accent)]/30 hover:bg-[var(--accent)] hover:text-[var(--accent-fg)] transition-colors cursor-pointer select-none align-middle focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
          >
            {labelNode}
          </button>
        );
        lastIndex = matchEnd;
      }
    }

    if (lastIndex < line.length) {
      parts.push(line.slice(lastIndex));
    }

    return (
      <React.Fragment key={lIdx}>
        {parts}
        {lIdx < lines.length - 1 && "\n"}
      </React.Fragment>
    );
  });
}

export function AskTab({
  documentId,
  onSelectCitation,
  externalPrompt,
  onClearExternalPrompt,
}: AskTabProps) {
  const [inputText, setInputText] = useState("");
  const [copiedMessageId, setCopiedMessageId] = useState<string | null>(null);
  const [showClearConfirmDialog, setShowClearConfirmDialog] = useState(false);
  const [consentModalDismissed, setConsentModalDismissed] = useState(false);
  const logRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Queries
  const { data: llmStatus } = useLlmStatus();
  const { data: suggestionsData } = useAskSuggestions(documentId);
  const { data: conversations } = useConversations(documentId);
  const { data: currentUser } = useQuery({
    queryKey: ["user-me"],
    queryFn: () => api.getMe(),
  });

  // Chat Hook
  const {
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
    deleteConversation,
    isDeletingConversation,
  } = useAskChat(documentId);

  const isLocalProvider =
    llmStatus?.provider === "local" ||
    llmStatus?.provider === "fake" ||
    Boolean((llmStatus as unknown as { is_local?: boolean })?.is_local);

  const isConsentRequired = Boolean(
    !isLocalProvider && llmStatus?.consent_required && !consentAccepted
  );

  const showConsentModal = isConsentRequired && !consentDeclined && !consentModalDismissed;

  // Handle external prompts from Clauses / Findings tabs
  useEffect(() => {
    if (externalPrompt) {
      if (typeof externalPrompt === "string") {
        askQuestion(externalPrompt);
      } else if (typeof externalPrompt === "object" && externalPrompt.question) {
        askQuestion(externalPrompt.question, {
          focus_clause_ids: externalPrompt.focus_clause_ids,
        });
      }
      onClearExternalPrompt?.();
    }
  }, [externalPrompt, askQuestion, onClearExternalPrompt]);

  // Auto-scroll to bottom of messages feed when new chunks or messages arrive
  // Scroll only the message log. scrollIntoView would also scroll the window.
  useEffect(() => {
    const log = logRef.current;
    if (log) log.scrollTop = log.scrollHeight;
  }, [messages, streamingMessage]);

  const isVerified = currentUser?.email_verified ?? true;
  const isAvailable = llmStatus?.available ?? true;

  const canSend =
    inputText.trim().length > 0 &&
    !isStreaming &&
    isVerified &&
    isAvailable &&
    !isConsentRequired &&
    !consentDeclined &&
    !rateLimitCountdown;

  const handleSend = () => {
    if (!canSend) return;
    const q = inputText;
    setInputText("");
    askQuestion(q);
    textareaRef.current?.focus();
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleCopy = async (messageId: string, content: string) => {
    try {
      await navigator.clipboard.writeText(content);
    } catch {
      return; // Clipboard blocked (permissions or insecure context): don't claim success.
    }
    setCopiedMessageId(messageId);
    setTimeout(() => setCopiedMessageId(null), 2000);
  };

  const suggestions = suggestionsData?.suggestions || [];

  const disclaimerText =
    llmStatus?.disclaimer ||
    "AI answers can be wrong. Check the cited clauses. Not legal advice.";

  return (
    <div className="flex h-full flex-col bg-[var(--bg-card)]">
      {/* Screen reader live region for completed answer */}
      <div aria-live="polite" aria-atomic="true" className="sr-only">
        {lastCompletedAnswer ? `Aeqi completed answer: ${lastCompletedAnswer}` : ""}
      </div>

      {/* 1. Header Toolbar */}
      <div className="border-b border-[var(--border-subtle)] bg-[var(--bg-card)] px-4 py-2.5 flex items-center justify-between text-xs">
        <div className="flex items-center gap-2">
          <div className="flex h-6 w-6 items-center justify-center rounded-xs bg-[var(--accent-subtle)] text-[var(--accent)] font-semibold">
            <Sparkles className="h-3.5 w-3.5" />
          </div>
          <div>
            <div className="flex items-center gap-1.5 flex-wrap">
              <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.84px] text-[var(--text-primary)]">Ask Aeqi</span>
              <span className="rounded-xs bg-[var(--bg-card-muted)] px-1.5 py-0.2 text-[10px] font-mono text-[var(--text-muted)] border border-[var(--border-subtle)]">
                {llmStatus?.model || "Aeqi Core"}
              </span>
              {isLocalProvider && (
                <span className="rounded-xs bg-[var(--bg-card-muted)] px-1.5 py-0.2 text-[10px] font-mono text-emerald-700 dark:text-emerald-400 border border-emerald-300 dark:border-emerald-800/60">
                  Runs on your computer
                </span>
              )}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          {conversations && conversations.length > 0 && (
            <select
              value={activeConversationId || ""}
              onChange={(e) => {
                if (e.target.value) {
                  selectConversation(e.target.value);
                } else {
                  setShowClearConfirmDialog(true);
                }
              }}
              aria-label="Select conversation"
              className="rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card-muted)] py-1 px-2 text-xs text-[var(--text-secondary)] focus:border-[var(--accent)] focus:outline-none max-w-[130px] sm:max-w-[180px] truncate"
            >
              <option value="">Current / New Thread</option>
              {conversations.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.title || `Thread ${c.id.slice(0, 6)}`} ({c.message_count})
                </option>
              ))}
            </select>
          )}

          {activeConversationId && (
            <button
              onClick={() => deleteConversation(activeConversationId)}
              disabled={isDeletingConversation}
              title="Delete current conversation"
              aria-label="Delete conversation"
              className="rounded-xs border border-[var(--border-subtle)] p-1 text-[var(--text-muted)] hover:text-red-600 hover:border-red-300 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          )}

          <button
            onClick={() => setShowClearConfirmDialog(true)}
            title="Clear conversation"
            aria-label="Clear conversation"
            className="flex items-center gap-1 rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-2 py-1 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--border-subtle)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
          >
            <Plus className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Clear</span>
          </button>
        </div>
      </div>

      {/* 2. Consent Declined Banner */}
      {consentDeclined && (
        <div className="border-b border-amber-200 dark:border-amber-900/60 bg-amber-50 dark:bg-amber-950/40 p-3 text-xs flex items-center justify-between text-amber-800 dark:text-amber-300">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 shrink-0 text-amber-600" />
            <span>AI analysis consent was declined for this session. Input is disabled.</span>
          </div>
          <button
            type="button"
            onClick={() => setConsentModalDismissed(false)}
            className="font-medium underline hover:text-amber-950 dark:hover:text-amber-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
          >
            Review consent
          </button>
        </div>
      )}

      {/* 3. Unverified User Banner */}
      {!isVerified && (
        <div className="border-b border-amber-200 dark:border-amber-900/60 bg-amber-50 dark:bg-amber-950/40 p-3 text-xs flex items-center gap-2 text-amber-800 dark:text-amber-300">
          <AlertCircle className="h-4 w-4 shrink-0 text-amber-600" />
          <span>
            Email verification required. Please check your inbox and verify your email address to use Ask Aeqi.
          </span>
        </div>
      )}

      {/* 4. Assistant Unavailable Banner */}
      {!isAvailable && (
        <div className="border-b border-amber-200 dark:border-amber-900/60 bg-amber-50 dark:bg-amber-950/40 p-3 text-xs flex items-center gap-2 text-amber-800 dark:text-amber-300">
          <AlertCircle className="h-4 w-4 shrink-0 text-amber-600" />
          <span>
            The assistant service is currently unavailable.
          </span>
        </div>
      )}

      {/* 5. Error Notice */}
      {error && (
        <div className="border-b border-red-200 dark:border-red-900/60 bg-red-50 dark:bg-red-950/40 p-2.5 text-xs flex items-center gap-2 text-red-700 dark:text-red-300">
          <AlertCircle className="h-4 w-4 shrink-0 text-red-600" />
          <span className="flex-1">{error}</span>
        </div>
      )}

      {/* 6. Messages Feed & Empty State */}
      <div
        ref={logRef}
        className="flex-1 overflow-y-auto p-4 space-y-4"
        role="log"
        aria-label="Conversation messages"
      >
        {messages.length === 0 && !streamingMessage && (
          <div className="py-8 px-2 text-center space-y-4 max-w-lg mx-auto">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xs bg-[var(--accent-subtle)] text-[var(--accent)] border border-[var(--accent)]/20 shadow-xs">
              <Bot className="h-6 w-6" />
            </div>

            <div className="space-y-1">
              <h3 className="text-sm font-semibold text-[var(--text-primary)]">
                Ask anything about this contract
              </h3>
              <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
                Aeqi analyzes contract clauses, verifies claims, and answers with clickable source citations.
              </p>
            </div>

            {/* Document Suggestions */}
            {suggestions.length > 0 && (
              <div className="pt-2 text-left space-y-2">
                <span className="block text-center font-mono text-[10.5px] font-semibold uppercase tracking-[1.4px] text-[var(--text-muted)]">
                  Suggested questions
                </span>
                <div className="flex flex-col gap-1.5">
                  {suggestions.slice(0, 4).map((s) => (
                    <button
                      key={s.id}
                      type="button"
                      onClick={() => {
                        setInputText(s.question);
                        askQuestion(s.question);
                        textareaRef.current?.focus();
                      }}
                      className="group flex items-start gap-2 rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-2.5 text-xs text-left text-[var(--text-secondary)] hover:border-[var(--accent)] hover:bg-[var(--accent-subtle)]/40 hover:text-[var(--text-primary)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                    >
                      <Sparkles className="h-3.5 w-3.5 text-[var(--accent)] mt-0.5 shrink-0 opacity-70 group-hover:opacity-100" />
                      <span className="leading-snug">{s.question}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Existing Messages */}
        {messages.map((m) => {
          const isUser = m.role === "user";
          const isDeclinedAdvice = m.status === "declined_advice" || m.verification_kind === "declined_advice";
          const isDeclinedInstruction = m.status === "declined_instruction" || m.verification_kind === "declined_instruction";
          const isDeclined = isDeclinedAdvice || isDeclinedInstruction;
          const isAbstention = m.status === "insufficient_evidence" || m.verification_kind === "abstention";
          const isEmptyResponse = m.status === "empty_response" || m.verification_kind === "empty_response";
          const isUnverified = m.verified === false && m.status !== "retrieve_only" && !isEmptyResponse && !isDeclined && !isAbstention;
          const isSearchMode = m.status === "retrieve_only";

          return (
            <div
              key={m.id}
              className={`flex flex-col ${isUser ? "items-end" : "items-start"}`}
            >
              <div
                className={`max-w-[90%] rounded-xs p-3.5 text-xs leading-relaxed shadow-xs ${
                  isUser
                    ? "bg-[var(--accent)] text-[var(--accent-fg)]"
                    : isDeclined
                    ? "border border-[var(--accent)]/25 bg-[var(--accent-subtle)] text-[var(--text-primary)]"
                    : "border border-[var(--border-subtle)] bg-[var(--bg-app)] text-[var(--text-primary)]"
                }`}
              >
                {!isUser && (
                  <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold text-[var(--accent)]">
                    <Sparkles className="h-3 w-3" />
                    <span>Aeqi</span>
                  </div>
                )}

                {/* Body Content - Plain Text with Clickable Citation Chips */}
                <div className="whitespace-pre-wrap break-words leading-relaxed font-sans">
                  {isUser
                    ? m.content
                    : renderAnswerTextWithCitations(
                        m.content,
                        isDeclined || isAbstention ? [] : m.citations || [],
                        onSelectCitation
                      )}
                </div>

                {/* Empty Model Response Banner with Retry */}
                {!isUser && isEmptyResponse && (
                  <div
                    role="alert"
                    className="mt-3 rounded-xs border border-red-200 bg-red-50 p-3 text-xs text-red-900 dark:border-red-900/60 dark:bg-red-950/40 dark:text-red-300"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-start gap-2">
                        <AlertTriangle className="h-4 w-4 shrink-0 text-red-600 dark:text-red-400 mt-0.5" />
                        <div>
                          <span className="font-semibold text-red-900 dark:text-red-200">Empty model response</span>
                          <p className="mt-0.5 text-[11px] text-red-700 dark:text-red-300">
                            The AI model returned an empty response. Please retry.
                          </p>
                        </div>
                      </div>
                      {(() => {
                        const msgIdx = messages.indexOf(m);
                        const prevUser = messages.slice(0, msgIdx >= 0 ? msgIdx : undefined).reverse().find((x) => x.role === "user");
                        return prevUser ? (
                          <button
                            type="button"
                            onClick={() => askQuestion(prevUser.content)}
                            disabled={isStreaming}
                            className="inline-flex shrink-0 items-center gap-1.5 rounded-xs border border-red-300 bg-white px-2.5 py-1 text-xs font-medium text-red-700 shadow-xs hover:bg-red-50 disabled:opacity-50 dark:border-red-800 dark:bg-red-900/50 dark:text-red-200"
                          >
                            <RotateCcw className="h-3.5 w-3.5" />
                            <span>Retry</span>
                          </button>
                        ) : null;
                      })()}
                    </div>
                  </div>
                )}

                {/* 1.1: Verification Banner for Unverified Claims */}
                {!isUser && isUnverified && (
                  <div
                    role="alert"
                    className="mt-3 rounded-xs border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-300"
                  >
                    <div className="flex items-start gap-2">
                      <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400 mt-0.5" />
                      <div className="space-y-1">
                        <span className="font-semibold">Couldn&apos;t verify</span>
                        {m.unverified_reasons && m.unverified_reasons.length > 0 ? (
                          <ul className="list-disc pl-4 space-y-0.5 text-[11px] opacity-90">
                            {m.unverified_reasons.map((r, i) => (
                              <li key={i}>{r}</li>
                            ))}
                          </ul>
                        ) : (
                          <p className="text-[11px] opacity-90">
                            Some cited clauses or statements could not be verified against the text.
                          </p>
                        )}
                      </div>
                    </div>
                  </div>
                )}

                {/* 1.1: Search Mode Banner for Retrieve-Only */}
                {!isUser && isSearchMode && (
                  <div className="mt-3 rounded-xs border border-[var(--accent)]/25 bg-[var(--accent-subtle)] p-3 text-xs text-[var(--text-primary)]">
                    <div className="flex items-start gap-2">
                      <FileText className="h-4 w-4 shrink-0 text-[var(--accent)] mt-0.5" />
                      <div className="space-y-1">
                        <span className="font-semibold">Search mode</span>
                        <p className="text-[11px] opacity-90">
                          AI generation unavailable. Showing closest retrieved contract clauses.
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                {/* 1.1: Hidden content notice (shown for any hidden text, incl. off-page) */}
                {!isUser && (m.hidden_text_excluded || m.hidden_content_detected) && (
                  <div className="mt-2 rounded-xs border border-[var(--accent)]/25 bg-[var(--accent-subtle)] p-2 text-[11px] text-[var(--text-primary)] flex items-center gap-1.5">
                    <AlertCircle className="h-3.5 w-3.5 shrink-0 text-[var(--accent)]" />
                    <span>
                      {m.hidden_text_excluded
                        ? "Hidden text in this document was not sent to the assistant."
                        : "Hidden content was found in this document. It was not used for this answer; see the integrity findings."}
                    </span>
                  </div>
                )}

                {/* 1.1: Identifiers Masked Notice */}
                {!isUser && (m.masked_count ?? 0) > 0 && (
                  <div className="mt-2 rounded-xs border border-[var(--accent)]/25 bg-[var(--accent-subtle)] p-2 text-[11px] text-[var(--text-primary)] flex items-center gap-1.5">
                    <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-[var(--accent)]" />
                    <span>Personal identifiers were masked before sending.</span>
                  </div>
                )}

                {/* Collapsed "Sources searched" list for other retrieved clauses */}
                {!isUser && !isSearchMode && !isDeclined && !isAbstention && m.sources_searched && m.sources_searched.length > 0 && (
                  <details
                    className="mt-3 group rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] text-xs overflow-hidden"
                  >
                    <summary className="cursor-pointer list-none px-3 py-1.5 font-mono uppercase tracking-wider focus-visible:outline focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[var(--accent)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] flex items-center justify-between select-none">
                      <span className="flex items-center gap-1.5 text-[11px]">
                        <FileText className="h-3 w-3 text-[var(--accent)]" />
                        <span>Sources searched ({m.sources_searched.length})</span>
                      </span>
                      <ChevronDown className="size-3.5 text-[var(--text-muted)] transition-transform group-open:rotate-180" aria-hidden="true" />
                    </summary>
                    <div className="border-t border-[var(--border-subtle)] p-2 space-y-1.5 bg-[var(--bg-card-muted)]/50">
                      {m.sources_searched.map((c, i) => (
                        <button
                          type="button"
                          key={`${c.chunk_id}-${i}`}
                          onClick={() => onSelectCitation(c)}
                          className="block w-full cursor-pointer rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-2 text-left transition-colors hover:border-[var(--border-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                        >
                          <div className="flex items-center justify-between text-[11px] font-medium text-[var(--text-primary)]">
                            <span className="font-mono text-[var(--accent)]">
                              {c.clause_id ? (c.clause_id === "0" ? "Preamble" : `Clause ${c.clause_id}`) : `Ref ${i + 1}`}
                              {c.heading ? ` • ${c.heading}` : ""}
                            </span>
                            <span className="rounded-xs bg-[var(--bg-card-muted)] px-1.5 py-0.2 text-[10px] font-mono text-[var(--text-muted)] border border-[var(--border-subtle)]">
                              Page {c.page}
                            </span>
                          </div>
                          {c.text_snippet && (
                            <p className="mt-1 text-[11px] text-[var(--text-secondary)] leading-relaxed italic line-clamp-3">
                              &ldquo;{c.text_snippet}&rdquo;
                            </p>
                          )}
                        </button>
                      ))}
                    </div>
                  </details>
                )}

                {/* Sources Disclosure for Search Mode (Retrieve-Only) */}
                {!isUser && isSearchMode && m.citations && m.citations.length > 0 && (
                  <details
                    open
                    className="mt-3 group rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] text-xs overflow-hidden"
                  >
                    <summary className="cursor-pointer list-none px-3 py-1.5 font-mono uppercase tracking-wider focus-visible:outline focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[var(--accent)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] flex items-center justify-between select-none">
                      <span className="flex items-center gap-1.5 text-[11px]">
                        <FileText className="h-3 w-3 text-[var(--accent)]" />
                        <span>Sources ({m.citations.length})</span>
                      </span>
                      <ChevronDown className="size-3.5 text-[var(--text-muted)] transition-transform group-open:rotate-180" aria-hidden="true" />
                    </summary>
                    <div className="border-t border-[var(--border-subtle)] p-2 space-y-1.5 bg-[var(--bg-card-muted)]/50">
                      {m.citations.map((c, i) => (
                        <button
                          type="button"
                          key={`${c.chunk_id}-${i}`}
                          onClick={() => onSelectCitation(c)}
                          className="block w-full cursor-pointer rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-2 text-left transition-colors hover:border-[var(--border-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                        >
                          <div className="flex items-center justify-between text-[11px] font-medium text-[var(--text-primary)]">
                            <span className="font-mono text-[var(--accent)]">
                              {c.clause_id ? (c.clause_id === "0" ? "Preamble" : `Clause ${c.clause_id}`) : `Ref ${i + 1}`}
                              {c.heading ? ` • ${c.heading}` : ""}
                            </span>
                            <span className="rounded-xs bg-[var(--bg-card-muted)] px-1.5 py-0.2 text-[10px] font-mono text-[var(--text-muted)] border border-[var(--border-subtle)]">
                              Page {c.page}
                            </span>
                          </div>
                          {c.text_snippet && (
                            <p className="mt-1 text-[11px] text-[var(--text-secondary)] leading-relaxed italic line-clamp-3">
                              &ldquo;{c.text_snippet}&rdquo;
                            </p>
                          )}
                        </button>
                      ))}
                    </div>
                  </details>
                )}

                {/* 1.6: Assistant Actions Bar (Copy, Regenerate, Metrics) */}
                {!isUser && (
                  <div className="mt-3 pt-2 border-t border-[var(--border-subtle)] flex items-center justify-between text-[11px]">
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => handleCopy(m.id, m.content)}
                        aria-label={copiedMessageId === m.id ? "Answer copied" : "Copy answer"}
                        className="inline-flex items-center gap-1 rounded-xs px-2 py-1 text-[11px] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-card-muted)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                      >
                        {copiedMessageId === m.id ? (
                          <>
                            <Check className="h-3 w-3 text-emerald-600" />
                            <span>Copied!</span>
                          </>
                        ) : (
                          <>
                            <Copy className="h-3 w-3" />
                            <span>Copy</span>
                          </>
                        )}
                      </button>
                      <button
                        type="button"
                        onClick={() => regenerateAnswer(m.id)}
                        disabled={isStreaming}
                        aria-label="Regenerate answer"
                        className="inline-flex items-center gap-1 rounded-xs px-2 py-1 text-[11px] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-card-muted)] transition-colors disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                      >
                        <RotateCcw className="h-3 w-3" />
                        <span>Regenerate</span>
                      </button>
                    </div>
                    {(m.latency_ms || m.token_count) && (
                      <div className="flex items-center gap-1.5 text-[10px] text-[var(--text-muted)] font-mono">
                        {m.latency_ms && <span>{m.latency_ms}ms</span>}
                        {m.token_count && <span>• {m.token_count} tokens</span>}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          );
        })}

        {/* Live Streaming Message */}
        {streamingMessage && (
          <div className="flex flex-col items-start">
            <div className="max-w-[90%] rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-app)] p-3.5 text-xs text-[var(--text-primary)] leading-relaxed shadow-xs">
              <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold text-[var(--accent)]">
                <Sparkles className="h-3 w-3 animate-spin" />
                <span>Aeqi is generating...</span>
              </div>

              <div className="whitespace-pre-wrap break-words leading-relaxed font-sans">
                {streamingMessage.content ? (
                  <>
                    {renderAnswerTextWithCitations(
                      streamingMessage.content,
                      streamingMessage.citations,
                      onSelectCitation
                    )}
                    <span className="inline-block w-1.5 h-3.5 ml-0.5 bg-[var(--accent)] animate-pulse align-middle" />
                  </>
                ) : (
                  <span className="text-[var(--text-muted)] italic flex items-center gap-1.5">
                    <Clock className="h-3 w-3 animate-pulse" />
                    Reviewing contract evidence...
                  </span>
                )}
              </div>
            </div>
          </div>
        )}

      </div>

      {/* 7. Input Controls Bar */}
      <div className="border-t border-[var(--border-subtle)] bg-[var(--bg-card)] p-3 space-y-2">
        {/* Rate limit countdown banner */}
        {rateLimitCountdown !== null && (
          <div className="rounded-xs bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/60 p-2 text-[11px] text-amber-800 dark:text-amber-300 flex items-center justify-between">
            <span className="flex items-center gap-1.5">
              <Clock className="h-3.5 w-3.5" />
              <span>Rate limit active. Please wait {rateLimitCountdown}s before asking again.</span>
            </span>
          </div>
        )}

        <div className="relative rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-app)] focus-within:border-[var(--accent)] transition-colors">
          <textarea
            ref={textareaRef}
            rows={2}
            value={inputText}
            onChange={(e) => setInputText(e.target.value.slice(0, 1000))}
            onKeyDown={handleKeyDown}
            aria-label="Question about this contract"
            maxLength={1000}
            disabled={!isVerified || !isAvailable || isConsentRequired || consentDeclined || Boolean(rateLimitCountdown)}
            placeholder={
              !isVerified
                ? "Verify your email to ask questions..."
                : !isAvailable
                ? "Assistant is currently unavailable..."
                : consentDeclined
                ? "AI analysis consent was declined for this session."
                : isConsentRequired
                ? "Accept privacy consent to continue..."
                : "Ask Aeqi a question about this contract..."
            }
            className="w-full resize-none bg-transparent p-3 pr-20 text-xs text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:outline-none disabled:cursor-not-allowed disabled:opacity-50"
          />

          <div className="flex items-center justify-between px-3 pb-2 text-[11px]">
            <span
              className={`font-mono text-[10px] ${
                inputText.length > 900
                  ? "text-amber-600 font-semibold"
                  : "text-[var(--text-muted)]"
              }`}
            >
              {inputText.length} / 1000
            </span>

            <div className="flex items-center gap-1.5">
              {isStreaming ? (
                <button
                  type="button"
                  onClick={stopGeneration}
                  aria-label="Stop generating"
                  className="inline-flex items-center gap-1 rounded-xs bg-red-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-red-700 transition-colors shadow-xs focus-visible:outline focus-visible:outline-2 focus-visible:outline-red-600"
                >
                  <Square className="h-3 w-3 fill-current" />
                  <span>Stop</span>
                </button>
              ) : (
                <button
                  type="button"
                  onClick={handleSend}
                  disabled={!canSend}
                  aria-label="Send question"
                  className="inline-flex items-center gap-1 rounded-xs bg-[var(--accent)] px-2.5 py-1 text-xs font-medium text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] transition-colors disabled:opacity-40 disabled:cursor-not-allowed shadow-xs focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                >
                  <ArrowUp className="h-3.5 w-3.5" />
                  <span>Send</span>
                </button>
              )}
            </div>
          </div>
        </div>

        {/* 1.2: Informational Legal Disclaimer */}
        <p className="text-[10px] text-center text-[var(--text-muted)] leading-tight">
          {disclaimerText}
        </p>
      </div>

      {/* 1.3: Consent Dialog reusing DeleteDialog overlay and content classes */}
      <Dialog.Root
        open={showConsentModal}
        onOpenChange={(open) => {
          if (!open) setConsentModalDismissed(true);
        }}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-50 bg-stone-950/40 backdrop-blur-sm transition-opacity" />
          <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-full max-w-md -translate-x-1/2 -translate-y-1/2 rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-6 shadow-xl focus:outline-none">
            <div className="flex items-start gap-4">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xs bg-[var(--accent-subtle)] text-[var(--accent)]">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div className="flex-1">
                <Dialog.Title className="text-base font-semibold text-[var(--text-primary)]">
                  AI Analysis Privacy Consent
                </Dialog.Title>
                <Dialog.Description className="mt-2 text-sm text-[var(--text-secondary)] leading-relaxed">
                  {llmStatus?.consent_text ||
                    "Contract excerpts are processed by the configured AI provider strictly to answer your questions. No contract data is used for model training."}
                </Dialog.Description>
              </div>
              <Dialog.Close asChild>
                <button
                  onClick={() => {
                    setConsentModalDismissed(true);
                    declineConsent();
                  }}
                  className="rounded-xs p-1 text-[var(--text-muted)] hover:text-[var(--text-primary)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                  aria-label="Close"
                >
                  <X className="h-4 w-4" />
                </button>
              </Dialog.Close>
            </div>

            <div className="mt-6 flex justify-end gap-3">
              <Dialog.Close asChild>
                <button
                  type="button"
                  onClick={() => {
                    setConsentModalDismissed(true);
                    declineConsent();
                  }}
                  className="rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] px-4 py-2 text-sm font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-card-muted)] hover:text-[var(--text-primary)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                >
                  Cancel
                </button>
              </Dialog.Close>
              <button
                type="button"
                onClick={() => {
                  acceptConsent();
                  setConsentModalDismissed(true);
                }}
                className="inline-flex items-center gap-1.5 rounded-xs bg-[var(--accent)] px-4 py-2 text-sm font-medium text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
              >
                <span>Use anyway</span>
              </button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>

      {/* 1.6: Clear Conversation Confirmation Dialog reusing DeleteDialog classes */}
      <Dialog.Root open={showClearConfirmDialog} onOpenChange={setShowClearConfirmDialog}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-50 bg-stone-950/40 backdrop-blur-sm transition-opacity" />
          <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-full max-w-md -translate-x-1/2 -translate-y-1/2 rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-6 shadow-xl focus:outline-none">
            <div className="flex items-start gap-4">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xs bg-amber-100 text-amber-600 dark:bg-amber-950 dark:text-amber-400">
                <AlertTriangle className="h-5 w-5" />
              </div>
              <div className="flex-1">
                <Dialog.Title className="text-base font-semibold text-[var(--text-primary)]">
                  Clear conversation
                </Dialog.Title>
                <Dialog.Description className="mt-2 text-sm text-[var(--text-secondary)] leading-relaxed">
                  Are you sure you want to clear this conversation? Your current thread messages will be removed from view.
                </Dialog.Description>
              </div>
              <Dialog.Close asChild>
                <button
                  className="rounded-xs p-1 text-[var(--text-muted)] hover:text-[var(--text-primary)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                  aria-label="Close"
                >
                  <X className="h-4 w-4" />
                </button>
              </Dialog.Close>
            </div>

            <div className="mt-6 flex justify-end gap-3">
              <Dialog.Close asChild>
                <button
                  type="button"
                  className="rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] px-4 py-2 text-sm font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-card-muted)] hover:text-[var(--text-primary)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                >
                  Cancel
                </button>
              </Dialog.Close>
              <button
                type="button"
                onClick={() => {
                  clearChat();
                  setShowClearConfirmDialog(false);
                }}
                className="inline-flex items-center gap-1.5 rounded-xs bg-[var(--accent)] px-4 py-2 text-sm font-medium text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
              >
                <span>Clear conversation</span>
              </button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
