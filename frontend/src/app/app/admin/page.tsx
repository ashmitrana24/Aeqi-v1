"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Download, KeyRound, Loader2, MessageSquare } from "lucide-react";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import { EmptyState, Frame, INPUT, Kicker, LABEL, Notice, tactileButtonClasses } from "@/components/ui";

const TH = "px-4 py-2 text-left font-mono text-[10.5px] font-semibold uppercase tracking-[1.2px] text-[var(--text-muted)]";
const TD = "px-4 py-2.5 align-top text-sm text-[var(--text-primary)]";

export default function AdminPage() {
  const { data: user, isLoading } = useQuery({ queryKey: ["currentUser"], queryFn: () => api.getCurrentUser(), retry: false });

  if (isLoading) {
    return (
      <p className="mx-auto mt-16 flex items-center gap-2 text-sm text-[var(--text-muted)]" role="status">
        <Loader2 className="size-4 animate-spin text-[var(--accent)]" aria-hidden="true" />
        Loading…
      </p>
    );
  }
  if (!user?.is_admin) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-16">
        <EmptyState title="Page not found" description="This page does not exist." />
      </div>
    );
  }

  return (
    <div className="mx-auto w-full max-w-5xl px-4 py-8 sm:px-6 sm:py-10">
      <Link
        href="/app"
        className="mb-6 inline-flex items-center gap-1.5 rounded-xs text-sm text-[var(--text-secondary)] transition-colors hover:text-[var(--text-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
      >
        <ArrowLeft className="size-3.5" aria-hidden="true" />
        Return to Workbench
      </Link>
      <div className="mb-8">
        <Kicker>Admin</Kicker>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[var(--text-primary)] sm:text-3xl">Beta admin</h1>
        <p className="mt-2 text-sm text-[var(--text-secondary)]">Invite codes for new testers, and the feedback they send.</p>
      </div>
      <div className="space-y-6">
        <Invites />
        <Feedback />
      </div>
    </div>
  );
}

function Invites() {
  const queryClient = useQueryClient();
  const [maxUses, setMaxUses] = useState(1);
  const [days, setDays] = useState(14);
  const { data: invites = [] } = useQuery({ queryKey: ["admin", "invites"], queryFn: () => api.adminListInvites() });
  const create = useMutation({
    mutationFn: () => api.adminCreateInvite(maxUses, days),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "invites"] }),
  });
  const inviteLink = (code: string) => `${window.location.origin}/login?mode=signup&invite=${encodeURIComponent(code)}`;

  return (
    <Frame
      aria-labelledby="invites-heading"
      kicker={
        <span id="invites-heading" className="inline-flex items-center gap-1.5">
          <KeyRound className="size-3.5" aria-hidden="true" />
          Invite codes
        </span>
      }
    >
      <form
        className="flex flex-wrap items-end gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          create.mutate();
        }}
      >
        <div>
          <label htmlFor="invite-uses" className={LABEL}>Signups allowed</label>
          <input id="invite-uses" type="number" min={1} max={100} value={maxUses} onChange={(e) => setMaxUses(Number(e.target.value))} className={`${INPUT} w-32`} />
        </div>
        <div>
          <label htmlFor="invite-days" className={LABEL}>Expires after (days)</label>
          <input id="invite-days" type="number" min={1} max={365} value={days} onChange={(e) => setDays(Number(e.target.value))} className={`${INPUT} w-32`} />
        </div>
        <button type="submit" disabled={create.isPending} className={tactileButtonClasses("primary", "md")}>
          {create.isPending && <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />}
          Create code
        </button>
      </form>
      {create.isError && (
        <div className="mt-3">
          <Notice tone="error">{create.error instanceof Error ? create.error.message : "Could not create the code."}</Notice>
        </div>
      )}
      {create.data && (
        <div className="mt-3">
          <Notice tone="success">
            Code <span className="font-mono">{create.data.code}</span> created. Share this link:{" "}
            <span className="break-all font-mono">{inviteLink(create.data.code)}</span>
          </Notice>
        </div>
      )}

      {invites.length > 0 && (
        <div className="mt-5 overflow-x-auto border-t border-[var(--border-subtle)]">
          <table className="w-full">
            <thead>
              <tr>
                <th className={TH}>Code</th>
                <th className={TH}>Used</th>
                <th className={TH}>Expires</th>
                <th className={TH}>Created</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {invites.map((inv) => (
                <tr key={inv.code}>
                  <td className={`${TD} font-mono`}>{inv.code}</td>
                  <td className={`${TD} font-mono`}>{inv.used_count}/{inv.max_uses}</td>
                  <td className={TD}>{inv.expires_at ? formatDate(inv.expires_at) : "Never"}</td>
                  <td className={TD}>{formatDate(inv.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Frame>
  );
}

function Feedback() {
  const { data: items = [], isLoading } = useQuery({ queryKey: ["admin", "feedback"], queryFn: () => api.adminListFeedback() });

  return (
    <Frame
      aria-labelledby="feedback-heading"
      kicker={
        <span id="feedback-heading" className="inline-flex items-center gap-1.5">
          <MessageSquare className="size-3.5" aria-hidden="true" />
          Feedback
        </span>
      }
      actions={
        <a href={api.feedbackCsvUrl} download className={tactileButtonClasses("secondary", "sm")}>
          <Download className="size-3.5" aria-hidden="true" />
          Export CSV
        </a>
      }
    >
      {isLoading ? (
        <p className="text-sm text-[var(--text-muted)]" role="status">Loading feedback…</p>
      ) : items.length === 0 ? (
        <EmptyState title="No feedback yet" description="Testers can send feedback from the Feedback button in the header." />
      ) : (
        <ul className="divide-y divide-[var(--border-subtle)]">
          {items.map((fb) => (
            <li key={fb.id} className="py-3">
              <p className="whitespace-pre-wrap text-sm text-[var(--text-primary)]">{fb.message}</p>
              <p className="mt-1 font-mono text-[10.5px] text-[var(--text-muted)]">
                {fb.email} · {fb.page || "—"} · {formatDate(fb.created_at)}
              </p>
            </li>
          ))}
        </ul>
      )}
    </Frame>
  );
}
