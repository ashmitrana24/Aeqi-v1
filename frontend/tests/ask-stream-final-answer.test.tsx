import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

vi.mock('@/lib/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/lib/api')>();
  return {
    ...actual,
    streamAskQuestion: vi.fn(async (_doc: string, _q: string, cb: {
      onMetadata: (m: unknown) => void; onDelta: (t: string) => void; onDone: (d: unknown) => void;
    }) => {
      cb.onMetadata({ conversation_id: 'conv_1', message_id: 'msg_1' });
      cb.onDelta('Notices go to [EMAIL_REDACTED_1].');
      cb.onDone({ status: 'answered', token_count: 5, latency_ms: 10, answer: 'Notices go to legal@acme.example.' });
    }),
  };
});

import { useAskChat } from '@/lib/hooks/use-ask';

function wrapper({ children }: { children: React.ReactNode }) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return <QueryClientProvider client={qc}>{children}</QueryClientProvider>;
}

describe('stream done event', () => {
  it('uses the server final answer (restored identifiers) instead of raw deltas', async () => {
    const { result } = renderHook(() => useAskChat('doc_1'), { wrapper });
    await act(async () => {
      await result.current.askQuestion('Where do notices go?');
    });
    const last = result.current.messages[result.current.messages.length - 1];
    expect(last.role).toBe('assistant');
    expect(last.content).toBe('Notices go to legal@acme.example.');
    expect(last.content).not.toContain('[EMAIL_REDACTED_1]');
  });
});
