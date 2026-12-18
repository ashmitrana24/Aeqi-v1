"use client";

import React, { useState, use } from "react";
import Link from "next/link";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  Sparkles,
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  ShieldAlert,
  Loader2,
  Check,
  AlertCircle,
  Info,
  RotateCcw,
} from "lucide-react";
import * as Dialog from "@radix-ui/react-dialog";

import {
  api,
  type ComparisonDetailResponse,
  type DiffSegment,
  type ExplainSummaryResponse,
} from "@/lib/api";
import { tactileButtonClasses } from "@/components/ui";
import { SeverityPill } from "@/components/severity-pill";

export const dynamic = "force-dynamic";

interface ComparePageProps {
  params: Promise<{ id: string }> | { id: string };
}

export default function CompareDetailPage({ params }: ComparePageProps) {
  const queryClient = useQueryClient();
  const resolvedParams = "then" in (params as object)
    ? use(params as Promise<{ id: string }>)
    : (params as { id: string });
  const comparisonId = resolvedParams.id;

  // Filter state: "Material only" ON by default
  const [materialOnly, setMaterialOnly] = useState<boolean>(true);

  // Consent modal state
  const [showConsentModal, setShowConsentModal] = useState<boolean>(false);
  const [consentGranted, setConsentGranted] = useState<boolean>(false);

  // Active findings tab: resolved | new | unchanged
  const [findingsTab, setFindingsTab] = useState<"resolved" | "new" | "unchanged">("new");

  // Highlighted change ID (e.g. from clicking citation [c1])
  const [highlightedChangeId, setHighlightedChangeId] = useState<string | null>(null);

  // 1. Query comparison detail
  const { data: comp, isLoading, isError, error } = useQuery<ComparisonDetailResponse>({
    queryKey: ["comparison", comparisonId],
    queryFn: () => api.getComparison(comparisonId),
  });

  // 2. Summary mutation
  const summaryMutation = useMutation({
    mutationFn: (grantConsent: boolean) =>
      api.explainComparisonSummary(comparisonId, { consent_granted: grantConsent }),
    onSuccess: (data: ExplainSummaryResponse) => {
      if (data.requires_consent) {
        setShowConsentModal(true);
      } else {
        queryClient.invalidateQueries({ queryKey: ["comparison", comparisonId] });
      }
    },
  });

  const handleExplainClick = () => {
    summaryMutation.mutate(consentGranted);
  };

  const handleAcceptConsent = () => {
    setConsentGranted(true);
    setShowConsentModal(false);
    summaryMutation.mutate(true);
  };

  if (isLoading) {
    return (
      <div className="flex h-[calc(100vh-3.5rem)] w-full flex-col items-center justify-center bg-[var(--bg-app)] gap-3">
        <Loader2 className="h-8 w-8 animate-spin text-[var(--accent)]" />
        <p className="text-sm font-medium text-[var(--text-secondary)]">
          Calculating deterministic clause alignment and differences...
        </p>
      </div>
    );
  }

  if (isError || !comp) {
    return (
      <div className="mx-auto max-w-4xl p-6">
        <div className="rounded-xs border border-red-200 dark:border-red-900/60 bg-red-50 dark:bg-red-950/40 p-6 text-center">
          <AlertCircle className="mx-auto h-8 w-8 text-red-600 mb-2" />
          <h2 className="text-base font-semibold text-red-800 dark:text-red-300">
            Failed to load comparison
          </h2>
          <p className="mt-1 text-xs text-red-700 dark:text-red-400">
            {(error as Error)?.message || "The comparison may not exist or belongs to another user."}
          </p>
          <div className="mt-4">
            <Link
              href="/app/compare"
              className="inline-flex items-center gap-1.5 rounded-xs bg-[var(--bg-card)] border border-[var(--border-subtle)] px-3 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--bg-card-muted)]"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              <span>Back to comparisons</span>
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const result = comp.result;
  const counts = result.counts || {
    unchanged: 0,
    modified: 0,
    added: 0,
    removed: 0,
    moved: 0,
    retitled: 0,
    material_changes: 0,
  };
  const isNoDifferences = counts.modified === 0 && counts.added === 0 && counts.removed === 0;
  const materialChanges = result.material_changes || [];
  const alignedClauses = result.aligned_clauses || [];
  const findingsDelta = result.findings_delta || { resolved: [], new: [], unchanged: [] };
  const summary = comp.summary || (summaryMutation.data && !summaryMutation.data.requires_consent ? summaryMutation.data : null);

  // Filter clauses if materialOnly is true
  const displayedClauses = materialOnly
    ? alignedClauses.filter(
        (c) =>
          c.status === "added" ||
          c.status === "removed" ||
          (c.status === "modified" && c.material_change_ids && c.material_change_ids.length > 0)
      )
    : alignedClauses;

  const scrollToChange = (cid: string) => {
    setHighlightedChangeId(cid);
    const el = document.getElementById(`change-${cid}`);
    if (el) {
      const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      el.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "center" });
    }
  };

  return (
    <div className="min-h-[calc(100vh-3.5rem)] bg-[var(--bg-app)] pb-16">
      {/* Top Breadcrumb & Metadata Navigation */}
      <div className="sticky top-14 z-20 border-b border-[var(--border-subtle)] bg-[var(--bg-card)]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <Link
              href="/app/compare"
              className="flex h-8 w-8 items-center justify-center rounded-xs border border-[var(--border-subtle)] text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-card-muted)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
              aria-label="Back to comparisons list"
            >
              <ArrowLeft className="h-4 w-4" />
            </Link>
            <div>
              <div className="flex items-center gap-2 text-[11px] text-[var(--text-muted)]">
                <span>Version Comparison</span>
                <span>•</span>
                <span>Algorithm {result.algorithm_version}</span>
              </div>
              <div className="flex items-center gap-2 text-sm font-semibold text-[var(--text-primary)]">
                <span className="truncate max-w-[180px] sm:max-w-xs">{comp.doc_a_name}</span>
                <span className="text-xs text-[var(--text-muted)] uppercase font-bold">vs</span>
                <span className="truncate max-w-[180px] sm:max-w-xs">{comp.doc_b_name}</span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleExplainClick}
              disabled={summaryMutation.isPending}
              className={tactileButtonClasses("primary", "sm")}
            >
              {summaryMutation.isPending ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  <span>Explaining...</span>
                </>
              ) : (
                <>
                  <Sparkles className="h-3.5 w-3.5" />
                  <span>Explain these changes</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 space-y-6">
        {/* Warning Banners */}
        {result.too_different && (
          <div className="rounded-xs border border-amber-300 dark:border-amber-900/60 bg-amber-50 dark:bg-amber-950/40 p-4 text-xs text-amber-900 dark:text-amber-200 flex items-start gap-3">
            <AlertTriangle className="h-5 w-5 shrink-0 text-amber-600 mt-0.5" />
            <div>
              <div className="font-semibold text-sm">Caution: High Structural Divergence</div>
              <p className="mt-0.5">
                Fewer than 20% of clauses aligned between these documents. These may be entirely different contracts or fundamentally restructured agreements.
              </p>
            </div>
          </div>
        )}

        {isNoDifferences && (
          <div className="rounded-xs border border-emerald-200 dark:border-emerald-900/60 bg-emerald-50 dark:bg-emerald-950/40 p-5 text-xs text-emerald-900 dark:text-emerald-200 flex items-start gap-3">
            <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-600 mt-0.5" />
            <div>
              <div className="font-semibold text-sm">No differences found</div>
              <p className="mt-0.5">
                Both documents contain identical substantive clauses after Unicode NFKC, whitespace, quote, and hyphenation normalisation.
              </p>
            </div>
          </div>
        )}

        {/* Metrics Grid */}
        <div className="grid grid-cols-2 gap-px overflow-hidden rounded-xs border border-[var(--border-subtle)] bg-[var(--border-subtle)] sm:grid-cols-3 lg:grid-cols-6">
          <div className="bg-[var(--bg-card)] p-3.5">
            <div className="font-mono text-[10px] font-semibold uppercase tracking-[1.2px] text-[var(--text-muted)]">
              Material Changes
            </div>
            <div className="mt-1.5 font-mono text-2xl font-medium text-[var(--accent)] tabular-nums">
              {counts.material_changes}
            </div>
          </div>
          <div className="bg-[var(--bg-card)] p-3.5">
            <div className="font-mono text-[10px] font-semibold uppercase tracking-[1.2px] text-[var(--text-muted)]">
              Modified Clauses
            </div>
            <div className="mt-1.5 font-mono text-2xl font-medium text-[var(--text-primary)] tabular-nums">
              {counts.modified}
            </div>
          </div>
          <div className="bg-[var(--bg-card)] p-3.5">
            <div className="font-mono text-[10px] font-semibold uppercase tracking-[1.2px] text-[var(--text-muted)]">
              Added Clauses
            </div>
            <div className="mt-1.5 font-mono text-2xl font-medium text-emerald-700 dark:text-emerald-400 tabular-nums">
              {counts.added}
            </div>
          </div>
          <div className="bg-[var(--bg-card)] p-3.5">
            <div className="font-mono text-[10px] font-semibold uppercase tracking-[1.2px] text-[var(--text-muted)]">
              Removed Clauses
            </div>
            <div className="mt-1.5 font-mono text-2xl font-medium text-red-700 dark:text-red-400 tabular-nums">
              {counts.removed}
            </div>
          </div>
          <div className="bg-[var(--bg-card)] p-3.5">
            <div className="font-mono text-[10px] font-semibold uppercase tracking-[1.2px] text-[var(--text-muted)]">
              Moved / Renumbered
            </div>
            <div className="mt-1.5 font-mono text-2xl font-medium text-[var(--accent)] tabular-nums">
              {counts.moved}
            </div>
          </div>
          <div className="bg-[var(--bg-card)] p-3.5">
            <div className="font-mono text-[10px] font-semibold uppercase tracking-[1.2px] text-[var(--text-muted)]">
              Unchanged
            </div>
            <div className="mt-1.5 font-mono text-2xl font-medium text-[var(--text-muted)] tabular-nums">
              {counts.unchanged}
            </div>
          </div>
        </div>

        {/* Explain Summary Loading State */}
        {summaryMutation.isPending && (
          <div
            data-testid="summary-loading-card"
            className="rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-5 space-y-2 animate-pulse"
          >
            <div className="flex items-center gap-2">
              <Loader2 className="h-4 w-4 animate-spin text-[var(--accent)]" />
              <span className="text-xs font-semibold text-[var(--text-secondary)]">
                Generating grounded explanation of changes...
              </span>
            </div>
            <p className="text-xs text-[var(--text-muted)]">
              Analyzing material differences and verifying clause citations against contract text.
            </p>
          </div>
        )}

        {/* Explain Summary Error State with Retry Button */}
        {summaryMutation.isError && (
          <div
            data-testid="summary-error-card"
            className="rounded-xs border border-red-200 dark:border-red-900/60 bg-red-50 dark:bg-red-950/40 p-4 text-xs flex items-start justify-between gap-3"
          >
            <div className="flex items-start gap-2.5 text-red-800 dark:text-red-300">
              <AlertCircle className="h-4 w-4 shrink-0 text-red-600 mt-0.5" />
              <div>
                <div className="font-semibold">Failed to explain changes</div>
                <p className="mt-0.5 text-red-700 dark:text-red-400">
                  {(summaryMutation.error as Error)?.message ||
                    "The explanation service is temporarily unavailable or hit a rate limit. Please retry."}
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleExplainClick}
              className="inline-flex items-center gap-1.5 shrink-0 rounded-xs bg-red-100 dark:bg-red-900/60 px-3 py-1.5 text-xs font-semibold text-red-700 dark:text-red-200 hover:bg-red-200 dark:hover:bg-red-800 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-red-500"
            >
              <RotateCcw className="h-3 w-3" />
              <span>Retry</span>
            </button>
          </div>
        )}

        {/* Explain Summary Block */}
        {!summaryMutation.isPending && summary && (
          <div
            data-testid="summary-card"
            className="rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-5 space-y-3"
          >
            <div className="flex items-center justify-between pb-2 border-b border-[var(--border-subtle)]">
              <div className="flex items-center gap-2">
                <div className="flex h-6 w-6 items-center justify-center rounded-xs bg-[var(--accent)]/10 text-[var(--accent)]">
                  <Sparkles className="h-3.5 w-3.5" />
                </div>
                <h2 className="text-xs font-bold uppercase tracking-wider text-[var(--text-primary)]">
                  AI Summary of Changes
                </h2>
              </div>
              <span className="text-[10px] px-2 py-0.5 rounded-xs bg-[var(--bg-card-muted)] text-[var(--text-muted)] font-mono">
                provider: {summary.provider}
              </span>
            </div>

            {/* Structured error reason with Retry button */}
            {summary.error_reason && (
              <div
                data-testid="summary-error-banner"
                className="rounded-xs border border-amber-300 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/50 p-3 text-xs text-amber-900 dark:text-amber-200 flex items-center justify-between gap-3"
              >
                <div className="flex items-start gap-2">
                  <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600 mt-0.5" />
                  <div>
                    <span className="font-semibold block">
                      {summary.error_reason === "empty_response" && "The AI model returned an empty response."}
                      {summary.error_reason === "rate_limited" && "AI provider rate limit reached."}
                      {summary.error_reason === "failed_verification" && "Could not verify AI summary against contract changes."}
                      {summary.error_reason === "provider_error" && "AI provider error occurred."}
                      {!["empty_response", "rate_limited", "failed_verification", "provider_error"].includes(summary.error_reason) && "Could not generate summary."}
                    </span>
                    {summary.verification_note && (
                      <p className="mt-0.5 text-amber-800/90 dark:text-amber-300/90">{summary.verification_note}</p>
                    )}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={handleExplainClick}
                  disabled={summaryMutation.isPending}
                  aria-label="Retry explaining changes"
                  className="shrink-0 inline-flex items-center gap-1.5 rounded-xs bg-[var(--accent)] px-3 py-1.5 text-xs font-semibold text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] transition-colors disabled:opacity-50"
                >
                  <RotateCcw className="h-3 w-3" />
                  <span>Retry</span>
                </button>
              </div>
            )}

            {/* Amber unverified note */}
            {!summary.verified && !summary.error_reason && (
              <div className="rounded-xs border border-amber-200 dark:border-amber-900/60 bg-amber-50 dark:bg-amber-950/40 p-3 text-xs text-amber-800 dark:text-amber-300 flex items-start gap-2">
                <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600 mt-0.5" />
                <div>
                  <span className="font-semibold">Couldn&apos;t verify AI summary; displaying verified change list.</span>
                  {summary.verification_note && (
                    <p className="mt-0.5 opacity-90">{summary.verification_note}</p>
                  )}
                </div>
              </div>
            )}

            {/* Note when verified but some unverified sentences were removed */}
            {summary.verified && summary.verification_note && (
              <div className="rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card-muted)] p-2.5 text-xs text-[var(--text-secondary)] flex items-center gap-2">
                <Info className="h-3.5 w-3.5 shrink-0 text-[var(--text-muted)]" />
                <span>{summary.verification_note}</span>
              </div>
            )}

            {/* Summary Text with Citation Chips or Non-empty Fallback */}
            {summary.summary && summary.summary.trim() ? (
              <div className="text-xs leading-relaxed text-[var(--text-primary)] whitespace-pre-line space-y-1">
                {summary.summary.split("\n").map((line, idx) => {
                  if (!line.trim()) return null;
                  // Render [cX] as clickable citation chips
                  const parts = line.split(/(\[c[0-9]+\])/g);
                  return (
                    <p key={idx}>
                      {parts.map((part, pIdx) => {
                        const match = part.match(/^\[(c[0-9]+)\]$/);
                        if (match) {
                          const cid = match[1];
                          return (
                            <button
                              key={pIdx}
                              type="button"
                              onClick={() => scrollToChange(cid)}
                              aria-label={`Jump to change ${cid}`}
                              className="inline-flex items-center mx-1 px-1.5 py-0.5 rounded-xs bg-[var(--accent)]/10 text-[var(--accent)] hover:bg-[var(--accent)] hover:text-[var(--accent-fg)] font-mono text-[11px] font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                              title={`Jump to change ${cid}`}
                            >
                              [{cid}]
                            </button>
                          );
                        }
                        return <span key={pIdx}>{part}</span>;
                      })}
                    </p>
                  );
                })}
              </div>
            ) : (
              <div className="text-xs leading-relaxed text-[var(--text-secondary)] italic py-1">
                No narrative summary could be generated for these changes. Review the detailed clause differences below.
              </div>
            )}
          </div>
        )}

        {/* Filter Controls */}
        <div className="flex items-center justify-between pt-2">
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold text-[var(--text-primary)]">
              Clause Differences
            </h2>
            <span className="text-xs text-[var(--text-muted)]">
              ({displayedClauses.length} {displayedClauses.length === 1 ? "clause" : "clauses"})
            </span>
          </div>

          <label className="flex items-center gap-2 cursor-pointer select-none text-xs font-medium text-[var(--text-secondary)]">
            <input
              type="checkbox"
              checked={materialOnly}
              onChange={(e) => setMaterialOnly(e.target.checked)}
              className="h-4 w-4 rounded-xs border-[var(--border-subtle)] text-[var(--accent)] focus:ring-[var(--accent)]"
            />
            <span>Material only</span>
          </label>
        </div>

        {/* Aligned Clauses & Changes List */}
        <div className="space-y-4">
          {displayedClauses.map((pair, pIdx) => {
            const hasMaterial = pair.material_change_ids && pair.material_change_ids.length > 0;
            const cidA = pair.clause_a_id;
            const cidB = pair.clause_b_id;

            return (
              <div
                key={pIdx}
                className="rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] overflow-hidden"
              >
                {/* Clause Header Bar */}
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border-subtle)] bg-[var(--bg-card-muted)]/50 px-4 py-2.5 text-xs">
                  <div className="flex items-center gap-2 flex-wrap">
                    {/* Status Badge */}
                    <span
                      className={`inline-flex items-center rounded-xs border border-transparent px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider ${
                        pair.status === "added"
                          ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300"
                          : pair.status === "removed"
                          ? "bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-300"
                          : pair.status === "modified"
                          ? "bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300"
                          : "bg-stone-100 text-stone-700 dark:bg-stone-800 dark:text-stone-300"
                      }`}
                    >
                      {pair.status}
                    </span>

                    {pair.moved && (
                      <span className="inline-flex items-center rounded-xs border border-[var(--accent)]/30 bg-[var(--accent-subtle)] px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-[var(--accent)]">
                        Moved / Renumbered
                      </span>
                    )}

                    {pair.retitled && (
                      <span className="inline-flex items-center rounded-xs border border-dashed border-[var(--border-hover)] px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-[var(--text-secondary)]">
                        Retitled
                      </span>
                    )}

                    {pair.rewritten && (
                      <span className="inline-flex items-center rounded-xs border border-amber-200 bg-amber-50 px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-amber-800 dark:border-amber-800/60 dark:bg-amber-950/40 dark:text-amber-300">
                        Rewritten
                      </span>
                    )}

                    {/* Clause Title */}
                    <span className="font-semibold text-[var(--text-primary)]">
                      {pair.heading_b || pair.heading_a || "Uncategorized"}
                    </span>
                  </div>

                  {/* Links to open clause in original documents */}
                  <div className="flex items-center gap-3 text-[11px]">
                    {cidA && (
                      <Link
                        href={`/app/documents/${comp.doc_a_id}`}
                        target="_blank"
                        rel="noopener"
                        className="inline-flex items-center gap-1 rounded-xs font-mono text-[var(--text-muted)] transition-colors hover:text-[var(--accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                      >
                        <span>A § {cidA}</span>
                        <ExternalLink className="size-3" aria-hidden="true" />
                        <span className="sr-only"> (opens version A report in a new tab)</span>
                      </Link>
                    )}
                    {cidA && cidB && <span className="text-[var(--text-muted)]">→</span>}
                    {cidB && (
                      <Link
                        href={`/app/documents/${comp.doc_b_id}`}
                        target="_blank"
                        rel="noopener"
                        className="inline-flex items-center gap-1 rounded-xs font-mono text-[var(--text-muted)] transition-colors hover:text-[var(--accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                      >
                        <span>B § {cidB}</span>
                        <ExternalLink className="size-3" aria-hidden="true" />
                        <span className="sr-only"> (opens version B report in a new tab)</span>
                      </Link>
                    )}
                  </div>
                </div>

                {/* Module 5 Type change indicator if available */}
                {(pair.type_a || pair.type_b) && pair.type_a !== pair.type_b && (
                  <div className="flex items-center gap-1.5 border-b border-[var(--border-subtle)] bg-[var(--accent-subtle)] px-4 py-1.5 text-[11px] text-[var(--text-primary)]">
                    <Info className="h-3.5 w-3.5 shrink-0" />
                    <span>Clause Type Classification:</span>
                    <span className="font-semibold">{pair.type_a || "None"}</span>
                    <span>→</span>
                    <span className="font-semibold">{pair.type_b || "None"}</span>
                  </div>
                )}

                {/* Diff Body with word-level highlights and +/- markers */}
                <div className="p-4 text-xs leading-relaxed font-sans">
                  {pair.diff_segments && pair.diff_segments.length > 0 ? (
                    <div className="space-x-1">
                      {pair.diff_segments.map((seg: DiffSegment, sIdx: number) => {
                        if (seg.op === "delete") {
                          return (
                            <span
                              key={sIdx}
                              className="inline-flex items-baseline bg-red-100 text-red-900 dark:bg-red-950/60 dark:text-red-200 line-through rounded-xs px-1 py-0.5"
                              title="Deleted in Version B"
                            >
                              <span className="select-none font-bold mr-0.5 text-red-600 dark:text-red-400">[-]</span>
                              {seg.text}
                            </span>
                          );
                        }
                        if (seg.op === "insert") {
                          return (
                            <span
                              key={sIdx}
                              className="inline-flex items-baseline bg-emerald-100 text-emerald-900 dark:bg-emerald-950/60 dark:text-emerald-200 underline decoration-emerald-500 rounded-xs px-1 py-0.5 font-medium"
                              title="Added in Version B"
                            >
                              <span className="select-none font-bold mr-0.5 text-emerald-600 dark:text-emerald-400">[+]</span>
                              {seg.text}
                            </span>
                          );
                        }
                        return <span key={sIdx} className="text-[var(--text-secondary)]">{seg.text}</span>;
                      })}
                    </div>
                  ) : (
                    <p className="text-[var(--text-muted)] italic">No clause text available.</p>
                  )}
                </div>

                {/* Specific Material Changes in this clause */}
                {hasMaterial && (
                  <div className="border-t border-[var(--border-subtle)] bg-[var(--bg-card-muted)]/30 px-4 py-3 space-y-2">
                    <div className="text-[10px] font-bold uppercase tracking-wider text-[var(--text-muted)]">
                      Material Changes In This Clause
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      {pair.material_change_ids.map((cid: string) => {
                        const ch = materialChanges.find((m) => m.id === cid);
                        if (!ch) return null;
                        const isHighlighted = highlightedChangeId === cid;

                        return (
                          <div
                            key={cid}
                            id={`change-${cid}`}
                            className={`rounded-xs border p-2.5 text-xs transition-colors ${
                              isHighlighted
                                ? "border-[var(--accent)] bg-[var(--accent)]/5 ring-1 ring-[var(--accent)]"
                                : "border-[var(--border-subtle)] bg-[var(--bg-card)]"
                            }`}
                          >
                            <div className="flex items-center justify-between mb-1.5">
                              <span className="font-mono font-bold text-[var(--accent)] text-[11px]">
                                [{ch.id}]
                              </span>
                              <span className="rounded-xs bg-stone-100 dark:bg-stone-800 px-1.5 py-0.5 text-[10px] font-medium text-[var(--text-muted)] capitalize">
                                {ch.kind.replace(/_/g, " ")}
                              </span>
                            </div>

                            {ch.old && (
                              <div className="text-red-700 dark:text-red-400 flex items-start gap-1">
                                <span className="font-bold select-none">[-]</span>
                                <span className="line-through">{ch.old}</span>
                              </div>
                            )}
                            {ch.new && (
                              <div className="text-emerald-700 dark:text-emerald-400 flex items-start gap-1 mt-0.5 font-medium">
                                <span className="font-bold select-none">[+]</span>
                                <span>{ch.new}</span>
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {/* Findings Delta Section */}
        <div className="mt-8 rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-5 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-3 border-b border-[var(--border-subtle)]">
            <div>
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-[var(--accent)]" />
                <h2 className="text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
                  Integrity &amp; Risk Findings Delta
                </h2>
              </div>
              <p className="mt-0.5 text-xs text-[var(--text-secondary)]">
                Tracking issues resolved or introduced between version A and version B.
              </p>
            </div>

            {/* Segmented Filter */}
            <div className="inline-flex rounded-xs border border-[var(--border-subtle)] p-0.5 bg-[var(--bg-card-muted)] text-xs">
              <button
                type="button"
                aria-pressed={findingsTab === "new"}
                onClick={() => setFindingsTab("new")}
                className={`rounded-xs px-3 py-1 font-medium transition-colors ${
                  findingsTab === "new"
                    ? "bg-[var(--bg-card)] text-red-600"
                    : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                }`}
              >
                New ({findingsDelta.new.length})
              </button>
              <button
                type="button"
                aria-pressed={findingsTab === "resolved"}
                onClick={() => setFindingsTab("resolved")}
                className={`rounded-xs px-3 py-1 font-medium transition-colors ${
                  findingsTab === "resolved"
                    ? "bg-[var(--bg-card)] text-emerald-600"
                    : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                }`}
              >
                Resolved ({findingsDelta.resolved.length})
              </button>
              <button
                type="button"
                aria-pressed={findingsTab === "unchanged"}
                onClick={() => setFindingsTab("unchanged")}
                className={`rounded-xs px-3 py-1 font-medium transition-colors ${
                  findingsTab === "unchanged"
                    ? "bg-[var(--bg-card)] text-[var(--text-primary)]"
                    : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                }`}
              >
                Unchanged ({findingsDelta.unchanged.length})
              </button>
            </div>
          </div>

          {/* Findings List */}
          <div className="space-y-2">
            {findingsDelta[findingsTab].length === 0 ? (
              <p className="text-xs text-[var(--text-muted)] italic py-4 text-center">
                No {findingsTab} findings between these two versions.
              </p>
            ) : (
              findingsDelta[findingsTab].map((f, idx) => (
                <div
                  key={idx}
                  className="rounded-xs border border-[var(--border-subtle)] p-3 text-xs space-y-1.5 hover:border-[var(--border-hover)] transition-colors"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <SeverityPill severity={f.severity as "low" | "medium" | "high" | "critical"} />
                      <span className="font-semibold text-[var(--text-primary)]">
                        {f.title || f.type.replace(/_/g, " ")}
                      </span>
                      {f.clause_ref && (
                        <span className="rounded-xs bg-[var(--bg-card-muted)] px-1.5 py-0.5 text-[10px] font-mono text-[var(--text-muted)]">
                          Clause {f.clause_ref}
                        </span>
                      )}
                    </div>
                  </div>
                  <p className="text-[var(--text-secondary)]">{f.explanation}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* AI Consent Dialog */}
      <Dialog.Root open={showConsentModal} onOpenChange={setShowConsentModal}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-50 bg-stone-950/40 backdrop-blur-sm animate-in fade-in duration-200" />
          <Dialog.Content
            aria-describedby="ai-consent-description"
            className="fixed left-1/2 top-1/2 z-50 w-full max-w-md -translate-x-1/2 -translate-y-1/2 rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-6 animate-in zoom-in-95 duration-200 focus:outline-none"
          >
            <div className="flex items-center gap-2 pb-3 border-b border-[var(--border-subtle)]">
              <div className="flex h-8 w-8 items-center justify-center rounded-xs bg-[var(--accent)]/10 text-[var(--accent)]">
                <Sparkles className="h-4 w-4" />
              </div>
              <Dialog.Title className="text-base font-semibold text-[var(--text-primary)]">
                Consent to AI Analysis
              </Dialog.Title>
            </div>

            <div id="ai-consent-description" className="mt-4 space-y-3 text-xs text-[var(--text-secondary)] leading-relaxed">
              <p>
                To generate a plain-English explanation of changes, material change excerpts (numbers, dates, clauses) are sent to the configured AI provider.
              </p>
              <p className="rounded-xs bg-[var(--bg-card-muted)] p-3 border border-[var(--border-subtle)] text-[11px]">
                <strong>Privacy Guarantee:</strong> Full contract documents are never sent. No user contract text is used for model training.
              </p>
            </div>

            <div className="mt-6 flex items-center justify-end gap-3 pt-3 border-t border-[var(--border-subtle)]">
              <Dialog.Close asChild>
                <button
                  type="button"
                  className="rounded-xs border border-[var(--border-subtle)] px-3 py-1.5 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-card-muted)]"
                >
                  Decline
                </button>
              </Dialog.Close>
              <button
                type="button"
                onClick={handleAcceptConsent}
                className="inline-flex items-center gap-1.5 rounded-xs bg-[var(--accent)] px-3.5 py-1.5 text-xs font-medium text-[var(--accent-fg)] hover:bg-[var(--accent-hover)]"
              >
                <Check className="h-3.5 w-3.5" />
                <span>Agree &amp; Summarise</span>
              </button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
