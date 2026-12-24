"use client";

import React, { useId, useState } from "react";
import { AlertTriangle, ChevronDown, ArrowRight } from "lucide-react";
import type { FindingResponse, RiskSummary, TopReason } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Frame, Kicker, StatGrid, StatTile } from "@/components/ui";
import { RiskBadge } from "./risk-badge";
import { RiskGauge } from "./risk-gauge";
import { SeverityPill } from "./severity-pill";

interface SummaryCardProps {
  summary: RiskSummary | null | undefined;
  onSelectFinding: (findingId: string, page?: number | null) => void;
  findings?: FindingResponse[];
}

export function SummaryCard({ summary, onSelectFinding, findings }: SummaryCardProps) {
  const [coverageExpanded, setCoverageExpanded] = useState(false);
  const caveatsId = useId();

  if (!summary) return null;

  const coverageWarnings = (summary.coverage_notes || []).filter((n) => n.level === "warning");
  const hasWarnings = coverageWarnings.length > 0;

  const countsCat = summary.counts_by_category || {};
  const topReasons = summary.top_reasons || [];

  return (
    <Frame as="section" aria-label="Integrity summary" className="overflow-hidden" flush>
      {hasWarnings && (
        <div
          role="region"
          aria-label="Analysis coverage caveats"
          className="border-b border-amber-200 bg-amber-50 px-6 py-3 text-sm text-amber-900 dark:border-amber-800/60 dark:bg-amber-950/40 dark:text-amber-200"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="flex items-center gap-2">
              <AlertTriangle className="size-4 shrink-0 text-amber-700 dark:text-amber-400" aria-hidden="true" />
              <span className="font-semibold">Limited analysis</span>
              <span className="text-xs opacity-80">
                {coverageWarnings.length} coverage warning{coverageWarnings.length > 1 ? "s" : ""}
              </span>
            </p>
            <button
              type="button"
              onClick={() => setCoverageExpanded(!coverageExpanded)}
              aria-expanded={coverageExpanded}
              aria-controls={caveatsId}
              className="inline-flex cursor-pointer items-center gap-1 rounded-xs font-mono text-[11px] uppercase tracking-wider hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-700"
            >
              {coverageExpanded ? "Hide caveats" : "View caveats"}
              <ChevronDown className={cn("size-3.5 transition-transform", coverageExpanded && "rotate-180")} aria-hidden="true" />
            </button>
          </div>
          {coverageExpanded && (
            <ul id={caveatsId} className="mt-2.5 list-disc space-y-1 border-t border-amber-200/70 pl-5 pt-2.5 text-xs leading-relaxed dark:border-amber-800/40">
              {coverageWarnings.map((w, idx) => (
                <li key={idx}>{w.message}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12">
        {/* Score */}
        <div className="flex flex-col items-center justify-center gap-3 border-b border-[var(--border-subtle)] p-6 lg:col-span-3 lg:border-b-0 lg:border-r">
          <Kicker>Integrity score</Kicker>
          <RiskGauge score={summary.score} band={summary.band} size={148} />
          <RiskBadge band={summary.band} score={summary.score} hasWarning={hasWarnings} size="md" showLabelText />
        </div>

        {/* Headline and top reasons */}
        <div className="flex flex-col justify-center p-6 lg:col-span-6">
          <Kicker>Summary</Kicker>
          <h2 className="mt-2 text-lg font-semibold leading-snug tracking-tight text-[var(--text-primary)] sm:text-xl">
            {summary.headline}
          </h2>
          <p className="mt-2 text-xs leading-relaxed text-[var(--text-muted)]">
            Checks for tampering and contradictions only. It does not judge whether the terms are fair or legal, and it
            can miss a deleted clause or an amount changed the same way everywhere. See the Clause risk tab for terms.
          </p>

          {topReasons.length > 0 && (
            <div className="mt-5">
              <Kicker className="mb-2">Start with</Kicker>
              <ol className="divide-y divide-[var(--border-subtle)] border-y border-[var(--border-subtle)]">
                {topReasons.slice(0, 3).map((reason: TopReason, idx: number) => {
                  const matchingFinding = findings?.find((f) => String(f.id) === String(reason.finding_id));
                  const displayTitle = matchingFinding?.title || reason.title;
                  return (
                    <li key={idx}>
                      <button
                        type="button"
                        onClick={() => reason.finding_id && onSelectFinding(reason.finding_id, reason.page)}
                        className="group flex w-full cursor-pointer items-center gap-3 py-2.5 text-left text-sm text-[var(--text-secondary)] transition-colors hover:text-[var(--text-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]"
                      >
                        <SeverityPill severity={reason.severity} size="sm" />
                        <span className="line-clamp-2 min-w-0 flex-1 font-medium text-[var(--text-primary)] sm:line-clamp-1">{displayTitle}</span>
                        {reason.clause_ref && (
                          <span className="shrink-0 font-mono text-[11px] text-[var(--text-muted)]">cl. {reason.clause_ref}</span>
                        )}
                        <ArrowRight
                          className="size-3.5 shrink-0 text-[var(--text-muted)] transition-colors group-hover:text-[var(--accent)]"
                          aria-hidden="true"
                        />
                      </button>
                    </li>
                  );
                })}
              </ol>
            </div>
          )}
        </div>

        {/* Counts */}
        <div className="flex items-center border-t border-[var(--border-subtle)] p-6 lg:col-span-3 lg:border-l lg:border-t-0">
          <StatGrid className="w-full grid-cols-1 sm:grid-cols-3 lg:grid-cols-1">
            <StatTile label="Tampering" value={countsCat.tampering || 0} />
            <StatTile label="Contradictions" value={countsCat.inconsistency || 0} />
            <StatTile label="Minor notes" value={summary.minor_notes_count || 0} />
          </StatGrid>
        </div>
      </div>
    </Frame>
  );
}
