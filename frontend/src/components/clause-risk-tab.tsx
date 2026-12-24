"use client";

import React from "react";
import { ArrowRight, Loader2 } from "lucide-react";
import type { ClauseRiskItem, ClauseRiskSummary } from "@/lib/api";
import { Kicker, Notice } from "@/components/ui";
import { SeverityPill } from "./severity-pill";

interface ClauseRiskTabProps {
  summary: ClauseRiskSummary | undefined;
  isError?: boolean;
  onSelectPage: (page: number) => void;
}

const BAND_LABEL: Record<string, string> = { low: "Low", medium: "Medium", high: "High" };

function measuredText(item: ClauseRiskItem): string {
  if (item.measured_precision == null || item.measured_on == null) {
    return "Accuracy of this check has not been measured.";
  }
  const correct = Math.round(item.measured_precision * item.measured_on);
  return `Correct on ${correct} of ${item.measured_on} test contracts where it raised this term.`;
}

function RiskItem({ item, onSelectPage }: { item: ClauseRiskItem; onSelectPage: (page: number) => void }) {
  const sources = item.sources ?? [];
  const hidden = (item.occurrences ?? 1) - sources.length;
  return (
    <li className="space-y-3 bg-[var(--bg-card)] p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h4 className="text-sm font-semibold text-[var(--text-primary)]">
          {item.title}
          {item.party && <span className="font-normal text-[var(--text-secondary)]"> ({item.party})</span>}
        </h4>
        <SeverityPill severity={item.severity} size="sm" />
      </div>
      <p className="text-sm leading-relaxed text-[var(--text-secondary)]">{item.why_it_matters}</p>
      <p className="text-sm leading-relaxed text-[var(--text-secondary)]">
        <span className="font-semibold text-[var(--text-primary)]">What to check: </span>
        {item.what_to_check}
      </p>
      {sources.map((source, idx) => (
        <figure key={idx} className="border-l-2 border-[var(--border-hover)] pl-3">
          <blockquote className="break-words text-xs leading-relaxed text-[var(--text-secondary)]">{source.evidence}</blockquote>
          <figcaption className="mt-1.5 flex flex-wrap items-center gap-3 font-mono text-[10.5px] text-[var(--text-muted)]">
            <span>§ {source.clause_id}</span>
            {source.page ? (
              <button
                type="button"
                onClick={() => onSelectPage(source.page as number)}
                className="inline-flex cursor-pointer items-center gap-1 rounded-xs text-[var(--accent)] hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
              >
                Page {source.page}
                <ArrowRight className="size-3" aria-hidden="true" />
              </button>
            ) : null}
          </figcaption>
        </figure>
      ))}
      {sources.length > 0 && hidden > 0 && (
        <p className="text-xs text-[var(--text-muted)]">{hidden} more in this contract.</p>
      )}
      <p className="text-xs text-[var(--text-muted)]">{measuredText(item)}</p>
    </li>
  );
}

/** Contract terms worth a closer look. Never combined with the integrity score. */
export function ClauseRiskTab({ summary, isError, onSelectPage }: ClauseRiskTabProps) {
  if (isError) {
    return (
      <div className="p-4">
        <Notice tone="error">Clause risk could not be loaded. Refresh the page to try again.</Notice>
      </div>
    );
  }
  if (!summary) {
    return (
      <div className="flex h-full items-center justify-center" role="status">
        <Loader2 className="size-5 animate-spin text-[var(--accent)]" aria-hidden="true" />
        <span className="sr-only">Loading clause risk</span>
      </div>
    );
  }

  const items = summary.items ?? [];
  const groups = [
    { label: "To review", note: null, items: items.filter((i) => i.status === "flagged") },
    {
      label: "Possible, check manually",
      note: "These checks are less certain, so they do not change the score.",
      items: items.filter((i) => i.status === "possible"),
    },
  ].filter((g) => g.items.length > 0);
  const skipped = Object.values(summary.checks_skipped ?? {}).filter((r) => r === "clause_boundaries_unreliable").length;

  return (
    <div className="h-full space-y-5 overflow-y-auto p-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <Kicker>Clause risk</Kicker>
          <p className="mt-1 text-sm text-[var(--text-secondary)]">{summary.headline}</p>
        </div>
        {summary.score != null && summary.band && (
          <p className="shrink-0 text-right" aria-label={`Clause risk score ${summary.score} out of 100, ${summary.band}`}>
            <span className="block font-mono text-2xl font-medium leading-none tabular-nums text-[var(--text-primary)]">
              {summary.score}
            </span>
            <span className="mt-1 block font-mono text-[10.5px] uppercase tracking-[1.2px] text-[var(--text-muted)]">
              {BAND_LABEL[summary.band]}
            </span>
          </p>
        )}
      </div>

      {skipped > 0 && (
        <p className="border-l-2 border-[var(--sev-medium)] pl-3 text-xs leading-relaxed text-[var(--text-secondary)]">
          {skipped} check{skipped === 1 ? " was" : "s were"} skipped because the clause boundaries in this file are unclear.
        </p>
      )}

      {groups.map((group) => (
        <section key={group.label} aria-label={group.label}>
          <h3 className="mb-2 font-mono text-[11px] font-semibold uppercase tracking-[1.2px] text-[var(--text-muted)]">
            {group.label} <span className="tabular-nums">{group.items.length}</span>
          </h3>
          {group.note && <p className="mb-2 text-xs text-[var(--text-muted)]">{group.note}</p>}
          <ul className="grid gap-px overflow-hidden rounded-xs border border-[var(--border-subtle)] bg-[var(--border-subtle)]">
            {group.items.map((item) => (
              <RiskItem key={item.rule} item={item} onSelectPage={onSelectPage} />
            ))}
          </ul>
        </section>
      ))}

      <p className="text-xs leading-relaxed text-[var(--text-muted)]">{summary.disclaimer}</p>
    </div>
  );
}
