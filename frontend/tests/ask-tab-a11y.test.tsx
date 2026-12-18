import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, act } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AskTab } from "@/components/ask-tab";
import * as askHooks from "@/lib/hooks/use-ask";

function wrapper({ children }: { children: React.ReactNode }) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return <QueryClientProvider client={qc}>{children}</QueryClientProvider>;
}

const citation = { clause_id: "4", chunk_id: "c4", heading: "Fees", text_snippet: "Fee is 10", page: 3 };

function mockHooks() {
  vi.spyOn(askHooks, "useAskChat").mockReturnValue({
    activeConversationId: null,
    messages: [
      { id: "u1", role: "user", content: "fee?" },
      { id: "a1", role: "assistant", content: "Closest clauses:", status: "retrieve_only", verified: true, citations: [citation] },
    ],
    streamingMessage: null, isStreaming: false, rateLimitCountdown: null, error: null,
    consentAccepted: true, consentDeclined: false, acceptConsent: vi.fn(), declineConsent: vi.fn(),
    askQuestion: vi.fn(), regenerateAnswer: vi.fn(), stopGeneration: vi.fn(), clearChat: vi.fn(),
    selectConversation: vi.fn(), lastCompletedAnswer: null, deleteConversation: vi.fn(), isDeletingConversation: false,
  } as unknown as ReturnType<typeof askHooks.useAskChat>);
  vi.spyOn(askHooks, "useLlmStatus").mockReturnValue({
    data: { available: true, model: "m", provider: "fake", consent_required: false, disclaimer: "AI" },
  } as unknown as ReturnType<typeof askHooks.useLlmStatus>);
  vi.spyOn(askHooks, "useAskSuggestions").mockReturnValue({ data: { suggestions: [] } } as unknown as ReturnType<typeof askHooks.useAskSuggestions>);
  vi.spyOn(askHooks, "useConversations").mockReturnValue({ data: [] } as unknown as ReturnType<typeof askHooks.useConversations>);
}

describe("AskTab accessibility and side effects", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    mockHooks();
  });

  it("names the question box and makes sources keyboard buttons", () => {
    const onSelect = vi.fn();
    render(<AskTab documentId="d" onSelectCitation={onSelect} />, { wrapper });
    expect(screen.getByRole("textbox", { name: "Question about this contract" })).toBeInTheDocument();
    const source = screen.getByRole("button", { name: /Clause 4 • Fees/ });
    fireEvent.click(source);
    expect(onSelect).toHaveBeenCalledWith(citation);
  });

  it("never scrolls the window when messages change", () => {
    const spy = vi.fn();
    window.HTMLElement.prototype.scrollIntoView = spy;
    render(<AskTab documentId="d" onSelectCitation={vi.fn()} />, { wrapper });
    expect(spy).not.toHaveBeenCalled();
  });

  it("does not claim a copy succeeded when the clipboard refuses", async () => {
    Object.assign(navigator, { clipboard: { writeText: vi.fn().mockRejectedValue(new Error("denied")) } });
    render(<AskTab documentId="d" onSelectCitation={vi.fn()} />, { wrapper });
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Copy answer" }));
    });
    expect(screen.queryByText("Copied!")).toBeNull();
  });
});

describe("AskTab copy failure", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    mockHooks();
  });
  it("says the copy failed when the clipboard refuses", async () => {
    Object.assign(navigator, { clipboard: { writeText: vi.fn().mockRejectedValue(new Error("denied")) } });
    render(<AskTab documentId="d" onSelectCitation={vi.fn()} />, { wrapper });
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Copy answer" }));
    });
    expect(screen.getByRole("button", { name: "Copy failed" })).toBeInTheDocument();
  });
});
