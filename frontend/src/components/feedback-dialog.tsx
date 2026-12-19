"use client";

import React, { useState } from "react";
import { usePathname } from "next/navigation";
import { Loader2, MessageSquare } from "lucide-react";
import * as Dialog from "@radix-ui/react-dialog";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import { DIALOG, LABEL, Notice, tactileButtonClasses } from "@/components/ui";

const MAX = 2000;

/** Header button that opens a short feedback form; the current path is sent with it. */
export function FeedbackDialog({ triggerClassName }: { triggerClassName?: string }) {
  const pathname = usePathname() ?? "";
  const [open, setOpen] = useState(false);
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);
  const [result, setResult] = useState<{ tone: "success" | "error"; text: string } | null>(null);

  const send = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!message.trim()) {
      setResult({ tone: "error", text: "Please write a message first." });
      return;
    }
    setSending(true);
    setResult(null);
    try {
      const res = await api.sendFeedback(message.trim(), pathname);
      setMessage("");
      setResult({ tone: "success", text: res.message });
    } catch (err: unknown) {
      setResult({ tone: "error", text: err instanceof Error ? err.message : "Could not send feedback." });
    } finally {
      setSending(false);
    }
  };

  return (
    <Dialog.Root
      open={open}
      onOpenChange={(next) => {
        if (sending) return;
        setOpen(next);
        if (next) setResult(null);
      }}
    >
      <Dialog.Trigger asChild>
        <button type="button" aria-label="Send feedback" className={triggerClassName}>
          <MessageSquare className="size-4" aria-hidden="true" />
          <span className="hidden font-mono text-[11px] uppercase tracking-[0.84px] lg:inline">Feedback</span>
        </button>
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-stone-950/40 backdrop-blur-sm" />
        <Dialog.Content className={cn(DIALOG, "border-[var(--border-subtle)]")}>
          <form onSubmit={send}>
            <div className="p-6">
              <Dialog.Title className="text-base font-semibold">Send feedback</Dialog.Title>
              <Dialog.Description className="mt-2 text-sm leading-relaxed text-[var(--text-secondary)]">
                What worked, what didn&apos;t, what you expected. Please don&apos;t paste contract text.
              </Dialog.Description>
              <label htmlFor="feedback-message" className={cn(LABEL, "mt-4")}>
                Message
              </label>
              <textarea
                id="feedback-message"
                value={message}
                maxLength={MAX}
                rows={5}
                onChange={(e) => setMessage(e.target.value)}
                className="w-full resize-y rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-3 text-sm text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none focus:ring-1 focus:ring-[var(--accent)]"
              />
              <p className="mt-1 text-right font-mono text-[10.5px] text-[var(--text-muted)]">
                {message.length}/{MAX}
              </p>
              {result && (
                <div className="mt-3">
                  <Notice tone={result.tone}>{result.text}</Notice>
                </div>
              )}
            </div>
            <div className="flex items-center justify-end gap-2 border-t border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-6 py-3">
              <Dialog.Close asChild>
                <button type="button" disabled={sending} className={tactileButtonClasses("secondary", "sm")}>
                  Close
                </button>
              </Dialog.Close>
              <button type="submit" disabled={sending} className={tactileButtonClasses("primary", "sm")}>
                {sending && <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />}
                {sending ? "Sending…" : "Send"}
              </button>
            </div>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
