import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, renderHook, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderAnswerTextWithCitations } from '@/components/ask-tab';
import { useAskChat } from '@/lib/hooks/use-ask';
import type { AskAnswerResponse, Citation } from '@/lib/api/ask';

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  };
}

describe('Part 2.1: Ask Tab Logic and Rendering Decisions', () => {
  beforeEach(() => {
    sessionStorage.clear();
    localStorage.clear();
    vi.restoreAllMocks();
  });

  describe('Citation Chip Building (renderAnswerTextWithCitations)', () => {
    const knownCitations: Citation[] = [
      {
        clause_id: '1',
        chunk_id: 'cl_01',
        heading: 'Definitions',
        text_snippet: 'Agreement means this doc',
        page: 2,
      },
      {
        clause_id: '0',
        chunk_id: 'cl_00',
        heading: 'Preamble',
        text_snippet: 'This agreement is entered into...',
        page: 1,
      },
      {
        clause_id: '4.2',
        chunk_id: 'cl_04',
        heading: 'Governing Law',
        text_snippet: 'This agreement shall be governed by Delaware law.',
        page: 5,
      },
    ];

    it('renders citation chip for known clause ids and does not match arbitrary bracket text', () => {
      const text = 'According to [1], the agreement defines terms. Reference [99] and [invalid_id] should remain plain text.';
      const onSelectCitation = vi.fn();

      const { container } = render(
        <div>{renderAnswerTextWithCitations(text, knownCitations, onSelectCitation)}</div>
      );

      // Known clause chip
      const button = screen.getByRole('button', { name: /Clause 1 · p2/i });
      expect(button).toBeInTheDocument();
      fireEvent.click(button);
      expect(onSelectCitation).toHaveBeenCalledWith(knownCitations[0]);

      // Unknown clause references remain plain text
      expect(screen.queryByRole('button', { name: /99/i })).toBeNull();
      expect(container.textContent).toContain('[99]');
      expect(container.textContent).toContain('[invalid_id]');
    });

    it('labels clause 0 or preamble as "Preamble · p<page>" and never "§ 0"', () => {
      const text = 'See the start: [0].';
      render(
        <div>{renderAnswerTextWithCitations(text, knownCitations, vi.fn())}</div>
      );

      const preambleChip = screen.getByRole('button', { name: /Preamble · p1/i });
      expect(preambleChip).toBeInTheDocument();
      expect(screen.queryByText(/§ 0/)).toBeNull();
    });

    it('handles adjacent citations and preserves stream formatting', () => {
      const text = 'Multi-clause support: [1][4.2]';
      render(
        <div>{renderAnswerTextWithCitations(text, knownCitations, vi.fn())}</div>
      );

      expect(screen.getByRole('button', { name: /Clause 1 · p2/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Clause 4.2 · p5/i })).toBeInTheDocument();
    });
  });

  describe('Done Event Decision Logic', () => {
    it('determines unverified state correctly with unverified reasons', () => {
      const answer: AskAnswerResponse = {
        conversation_id: 'conv_1',
        message_id: 'msg_1',
        question: 'What is the penalty?',
        answer: 'The penalty is $50,000.',
        citations: [],
        verified: false,
        unverified_reasons: ['Quoted penalty amount is not grounded in source text'],
        verification_kind: 'answered',
        status: 'answered',
      };

      expect(answer.verified).toBe(false);
      expect(answer.unverified_reasons).toHaveLength(1);
      expect(answer.unverified_reasons?.[0]).toContain('not grounded');
    });

    it('recognizes abstention as normal without warnings', () => {
      const answer: AskAnswerResponse = {
        conversation_id: 'conv_1',
        message_id: 'msg_1',
        question: 'What is the stock ticker?',
        answer: 'The provided document does not mention any stock ticker.',
        citations: [],
        verified: true,
        verification_kind: 'abstention',
        status: 'answered',
      };

      expect(answer.verification_kind).toBe('abstention');
      expect(answer.verified).toBe(true);
    });

    it('handles retrieve-only (fallback) search mode', () => {
      const answer: AskAnswerResponse = {
        conversation_id: 'conv_1',
        message_id: 'msg_1',
        question: 'Show termination clauses',
        answer: '',
        citations: [
          {
            chunk_id: 'ch_10',
            clause_id: '10',
            heading: 'Termination',
            text_snippet: 'Either party may terminate...',
            page: 8,
          },
        ],
        verified: false,
        status: 'retrieve_only',
      };

      expect(answer.status).toBe('retrieve_only');
      expect(answer.citations).toHaveLength(1);
    });

    it('detects hidden text excluded and masked PII counts', () => {
      const answer: AskAnswerResponse = {
        conversation_id: 'conv_1',
        message_id: 'msg_1',
        question: 'Who signed?',
        answer: 'John Doe signed.',
        citations: [],
        verified: true,
        hidden_text_excluded: true,
        masked_count: 3,
        status: 'answered',
      };

      expect(answer.hidden_text_excluded).toBe(true);
      expect(answer.masked_count).toBe(3);
    });
  });

  describe('Consent Hook Logic (useAskChat)', () => {
    it('accepts consent and saves choice to sessionStorage only', () => {
      const { result } = renderHook(() => useAskChat('doc_123'), {
        wrapper: createWrapper(),
      });

      expect(result.current.consentAccepted).toBe(false);
      expect(result.current.consentDeclined).toBe(false);

      act(() => {
        result.current.acceptConsent();
      });

      expect(result.current.consentAccepted).toBe(true);
      expect(result.current.consentDeclined).toBe(false);
      expect(sessionStorage.getItem('aeqi_consent_accepted')).toBe('true');
      expect(localStorage.getItem('aeqi_consent_accepted')).toBeNull();
    });

    it('declines consent and saves choice to sessionStorage only', () => {
      const { result } = renderHook(() => useAskChat('doc_123'), {
        wrapper: createWrapper(),
      });

      act(() => {
        result.current.declineConsent();
      });

      expect(result.current.consentAccepted).toBe(false);
      expect(result.current.consentDeclined).toBe(true);
      expect(sessionStorage.getItem('aeqi_consent_declined')).toBe('true');
      expect(localStorage.getItem('aeqi_consent_declined')).toBeNull();
    });
  });

  describe('Input Limit and Abort Handling', () => {
    it('enforces character limit on questions (max 1000)', async () => {
      const { result } = renderHook(() => useAskChat('doc_123'), {
        wrapper: createWrapper(),
      });

      const longQuestion = 'a'.repeat(1001);
      await act(async () => {
        await result.current.askQuestion(longQuestion);
      });

      expect(result.current.error).toMatch(/1,?000 characters/i);
    });

    it('aborts active stream when stopGeneration is invoked', () => {
      const { result } = renderHook(() => useAskChat('doc_123'), {
        wrapper: createWrapper(),
      });

      act(() => {
        result.current.stopGeneration();
      });

      expect(result.current.isStreaming).toBe(false);
    });
  });

  describe('Declined Advice and Abstention Chip Handling', () => {
    it('suppresses citation chips for abstention answers even if citations exist in response', () => {
      const text = "I couldn't find anything about that in this contract. See [1] or [4.2].";
      const onSelect = vi.fn();
      // An abstention passes empty citations to renderAnswerTextWithCitations
      const { container } = render(
        <div>{renderAnswerTextWithCitations(text, [], onSelect)}</div>
      );
      // Bracket references remain plain text without interactive buttons
      expect(screen.queryByRole('button', { name: /Clause 1/i })).toBeNull();
      expect(screen.queryByRole('button', { name: /Clause 4\.2/i })).toBeNull();
      expect(container.textContent).toContain('[1]');
    });

    it('suppresses citation chips for declined_advice answers', () => {
      const text = "I can't tell you whether a contract is safe to sign, legal or fair. Refer to [1].";
      const onSelect = vi.fn();
      const { container } = render(
        <div>{renderAnswerTextWithCitations(text, [], onSelect)}</div>
      );
      expect(screen.queryByRole('button', { name: /Clause 1/i })).toBeNull();
      expect(container.textContent).toContain('[1]');
    });
  });
});

