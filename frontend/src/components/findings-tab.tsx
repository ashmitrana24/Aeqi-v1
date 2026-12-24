"use client";

import React, { useState, useMemo } from "react";
import { Check, X, HelpCircle, FileSearch, ChevronDown, Sparkles } from "lucide-react";
import * as Accordion from "@radix-ui/react-accordion";
import type { FindingResponse } from "@/lib/api";
import { SeverityPill } from "./severity-pill";
import { EmptyState, Kicker } from "@/components/ui";
import { cn } from "@/lib/utils";

const CHIP =
  "cursor-pointer rounded-xs border px-2 py-1 font-mono text-[10.5px] uppercase tracking-wider transition-colors " +
  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[var(--accent)]";
const CHIP_ON = "border-[var(--text-primary)] bg-[var(--text-primary)] text-[var(--bg-card)]";
const CHIP_OFF = "border-[var(--border-subtle)] bg-[var(--bg-card)] text-[var(--text-muted)] hover:border-[var(--border-hover)] hover:text-[var(--text-primary)]";
const TAG = "rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-1.5 py-0.5 font-mono text-[10.5px] tabular-nums text-[var(--text-muted)]";
const ACTION =
  "inline-flex cursor-pointer items-center gap-1 rounded-xs border px-2 py-1 text-xs font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-40 " +
  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[var(--accent)]";

interface FindingsTabProps {
  findings: FindingResponse[];
  selectedFindingId: string | null;
  onSelectFinding: (findingId: string, page?: number | null) => void;
  onFeedbackChange: (findingId: string, verdict: "confirmed" | "dismissed" | null) => void;
  onAskAboutFinding?: (finding: FindingResponse) => void;
  isAskAvailable?: boolean;
  isUserVerified?: boolean;
}

const SEVERITY_RANK: Record<string, number> = {
  critical: 4,
  high: 3,
  medium: 2,
  low: 1,
};

export function FindingsTab({
  findings,
  selectedFindingId,
  onSelectFinding,
  onFeedbackChange,
  onAskAboutFinding,
  isAskAvailable = true,
  isUserVerified = true,
}: FindingsTabProps) {
  const [categoryFilter, setCategoryFilter] = useState<"all" | "tampering" | "inconsistency">("all");
  const [selectedSeverities, setSelectedSeverities] = useState<string[]>([
    "critical",
    "high",
    "medium",
    "low",
  ]);
  const [hideDismissed, setHideDismissed] = useState(false);

  // Split into scored vs minor notes (low or uncertain)
  const { scoredFindings, minorNotes } = useMemo(() => {
    const scored: FindingResponse[] = [];
    const minor: FindingResponse[] = [];

    findings.forEach((f) => {
      const sev = (f.severity || "low").toLowerCase();
      if (sev === "low" || f.uncertain) {
        minor.push(f);
      } else {
        scored.push(f);
      }
    });

    return { scoredFindings: scored, minorNotes: minor };
  }, [findings]);

  // Filter scored findings
  const filteredFindings = useMemo(() => {
    return scoredFindings
      .filter((f) => {
        if (categoryFilter !== "all" && f.category !== categoryFilter) return false;
        const sev = (f.severity || "low").toLowerCase();
        if (!selectedSeverities.includes(sev)) return false;
        if (hideDismissed && f.feedback?.verdict === "dismissed") return false;
        return true;
      })
      .sort((a, b) => {
        const sevA = SEVERITY_RANK[a.severity?.toLowerCase() || "low"] || 0;
        const sevB = SEVERITY_RANK[b.severity?.toLowerCase() || "low"] || 0;
        if (sevB !== sevA) return sevB - sevA; // severity descending
        return (a.page || 0) - (b.page || 0); // then page ascending
      });
  }, [scoredFindings, categoryFilter, selectedSeverities, hideDismissed]);

  // Up/Down moves between findings while focus is inside the list.
  // Scoped to the list so arrow keys still scroll the page elsewhere.
  const handleListKeyDown = (e: React.KeyboardEvent<HTMLElement>) => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    const target = e.target as HTMLElement;
    if (target.closest("input, textarea, [contenteditable=true]")) return;
    if (filteredFindings.length === 0) return;
    e.preventDefault();
    const currentIndex = filteredFindings.findIndex((f) => f.id === selectedFindingId);
    const nextIndex =
      e.key === "ArrowDown"
        ? (currentIndex + 1) % filteredFindings.length
        : (currentIndex - 1 + filteredFindings.length) % filteredFindings.length;
    const next = filteredFindings[nextIndex];
    onSelectFinding(next.id, next.page);
    e.currentTarget.querySelector<HTMLElement>(`[data-finding-id="${next.id}"]`)?.focus();
  };

  const toggleSeverity = (sev: string) => {
    setSelectedSeverities((prev) => (prev.includes(sev) ? prev.filter((s) => s !== sev) : [...prev, sev]));
  };

  const handleFeedback = (e: React.MouseEvent, f: FindingResponse, verdict: "confirmed" | "dismissed") => {
    e.stopPropagation();
    const current = f.feedback?.verdict;
    onFeedbackChange(f.id, current === verdict ? null : verdict);
  };

  return (
    <div className="flex h-full flex-col">
      {/* Filters */}
      <div className="space-y-2.5 border-b border-[var(--border-subtle)] bg-[var(--bg-card)] px-4 py-3">
        <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Filter by category">
          <Kicker className="mr-1 w-16">Category</Kicker>
          {(["all", "tampering", "inconsistency"] as const).map((cat) => (
            <button
              key={cat}
              type="button"
              aria-pressed={categoryFilter === cat}
              onClick={() => setCategoryFilter(cat)}
              className={cn(CHIP, categoryFilter === cat ? CHIP_ON : CHIP_OFF)}
            >
              {cat === "all" ? "All issues" : cat}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Filter by severity">
            <Kicker className="mr-1 w-16">Severity</Kicker>
            {["critical", "high", "medium", "low"].map((sev) => {
              const active = selectedSeverities.includes(sev);
              return (
                <button
                  key={sev}
                  type="button"
                  aria-pressed={active}
                  onClick={() => toggleSeverity(sev)}
                  className={cn(CHIP, active ? CHIP_ON : CHIP_OFF)}
                >
                  {sev}
                </button>
              );
            })}
          </div>

          <label className="flex cursor-pointer select-none items-center gap-1.5 text-xs text-[var(--text-secondary)]">
            <input
              type="checkbox"
              checked={hideDismissed}
              onChange={(e) => setHideDismissed(e.target.checked)}
              className="size-3.5 rounded-xs border-[var(--border-hover)] accent-[var(--accent)]"
            />
            Hide dismissed
          </label>
        </div>
      </div>

      {/* Findings */}
      <div className="flex-1 overflow-y-auto p-4" onKeyDown={handleListKeyDown}>
        {filteredFindings.length === 0 && (
          <EmptyState
            icon={<FileSearch className="size-5" />}
            title="No issues match these filters"
            description="Turn a severity or category back on to see more findings."
          />
        )}

        <ul className="space-y-3" aria-label="Findings">
          {filteredFindings.map((f) => {
            const isSelected = f.id === selectedFindingId;
            const verdict = f.feedback?.verdict;

            return (
              <li
                key={f.id}
                tabIndex={0}
                aria-current={isSelected ? "true" : undefined}
                onClick={() => onSelectFinding(f.id, f.page)}
                onKeyDown={(e) => {
                  if (e.target !== e.currentTarget) return;
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onSelectFinding(f.id, f.page);
                  }
                }}
                className={cn(
                  "group relative cursor-pointer rounded-xs border bg-[var(--bg-card)] p-4 transition-colors",
                  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]",
                  isSelected
                    ? "border-[var(--accent)] shadow-[inset_3px_0_0_var(--accent)]"
                    : "border-[var(--border-subtle)] hover:border-[var(--border-hover)]",
                  verdict === "dismissed" && "opacity-60",
                )}
                data-testid="finding-card"
                data-finding-id={f.id}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex min-w-0 flex-wrap items-center gap-2">
                    <SeverityPill severity={f.severity} size="sm" />
                    <h3 className="text-sm font-semibold text-[var(--text-primary)]">{f.title || f.type}</h3>
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    {f.clause_ref && <span className={TAG}>cl. {f.clause_ref}</span>}
                    {f.page && <span className={TAG}>p. {f.page}</span>}
                  </div>
                </div>

                <p className="mt-2 text-sm leading-relaxed text-[var(--text-secondary)]">{f.what_it_means || f.explanation}</p>

                {f.evidence && (
                  <figure className="mt-3 border-l-2 border-[var(--accent)] bg-[var(--bg-card-muted)] px-3 py-2.5">
                    <figcaption className="mb-1 select-none font-mono text-[10px] uppercase tracking-[1.4px] text-[var(--text-muted)]">
                      Evidence
                    </figcaption>
                    <code className="block whitespace-pre-wrap break-words font-mono text-[12.5px] leading-relaxed text-[var(--text-primary)] [word-break:normal]">
                      {f.evidence}
                    </code>
                  </figure>
                )}

                {f.what_to_check && (
                  <p className="mt-2.5 rounded-xs border border-amber-200 bg-amber-50 px-3 py-2 text-xs leading-relaxed text-amber-900 dark:border-amber-800/60 dark:bg-amber-950/40 dark:text-amber-200">
                    <strong className="font-semibold">What to check:</strong> {f.what_to_check}
                  </p>
                )}

                {f.uncertain && (
                  <p className="mt-2 inline-flex items-center gap-1 rounded-xs border border-dashed border-[var(--border-hover)] px-1.5 py-0.5 font-mono text-[10.5px] uppercase tracking-wider text-[var(--text-muted)]">
                    <HelpCircle className="size-3" aria-hidden="true" />
                    Uncertain / Heuristic signal
                  </p>
                )}

                <div className="mt-3.5 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--border-subtle)] pt-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-[10.5px] uppercase tracking-wider text-[var(--text-muted)]">
                      {verdict === "confirmed" ? "Issue confirmed" : verdict === "dismissed" ? "Not an issue" : "Unreviewed"}
                    </span>
                    {onAskAboutFinding && (
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onAskAboutFinding(f);
                        }}
                        disabled={!isAskAvailable || !isUserVerified}
                        title={
                          !isUserVerified
                            ? "Email verification required to use the assistant"
                            : !isAskAvailable
                              ? "Assistant is currently unavailable"
                              : "Explain finding in plain English"
                        }
                        aria-label="Explain in plain English"
                        className={cn(
                          ACTION,
                          "border-[var(--accent)]/30 bg-[var(--accent-subtle)] text-[var(--accent)] hover:border-[var(--accent)]",
                        )}
                      >
                        <Sparkles className="size-3" aria-hidden="true" />
                        Explain in plain English
                      </button>
                    )}
                  </div>

                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      aria-pressed={verdict === "confirmed"}
                      onClick={(e) => handleFeedback(e, f, "confirmed")}
                      className={cn(
                        ACTION,
                        verdict === "confirmed"
                          ? "border-emerald-700 bg-emerald-700 text-white"
                          : "border-[var(--border-subtle)] bg-[var(--bg-card)] text-[var(--text-secondary)] hover:border-emerald-600 hover:text-emerald-700 dark:hover:text-emerald-400",
                      )}
                    >
                      <Check className="size-3" aria-hidden="true" />
                      Confirm issue
                    </button>
                    <button
                      type="button"
                      aria-pressed={verdict === "dismissed"}
                      onClick={(e) => handleFeedback(e, f, "dismissed")}
                      className={cn(
                        ACTION,
                        verdict === "dismissed"
                          ? "border-stone-700 bg-stone-700 text-white dark:border-stone-300 dark:bg-stone-300 dark:text-stone-900"
                          : "border-[var(--border-subtle)] bg-[var(--bg-card)] text-[var(--text-secondary)] hover:border-[var(--border-hover)] hover:text-[var(--text-primary)]",
                      )}
                    >
                      <X className="size-3" aria-hidden="true" />
                      Not an issue
                    </button>
                  </div>
                </div>
              </li>
            );
          })}
        </ul>

        {minorNotes.length > 0 && (
          <Accordion.Root type="single" collapsible className="mt-4">
            <Accordion.Item value="minor-notes" className="rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card-muted)]">
              <Accordion.Header>
                <Accordion.Trigger className="group flex w-full cursor-pointer items-center justify-between px-4 py-3 text-left focus-visible:outline focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[var(--accent)]">
                  <span className="font-mono text-[11px] uppercase tracking-[0.84px] text-[var(--text-secondary)] group-hover:text-[var(--text-primary)]">
                    Minor notes and low-confidence items
                    <span className="ml-2 tabular-nums text-[var(--text-muted)]">{minorNotes.length}</span>
                  </span>
                  <ChevronDown className="size-4 text-[var(--text-muted)] transition-transform duration-200 group-data-[state=open]:rotate-180" aria-hidden="true" />
                </Accordion.Trigger>
              </Accordion.Header>
              <Accordion.Content className="space-y-2 border-t border-[var(--border-subtle)] p-4">
                <p className="text-xs text-[var(--text-muted)]">
                  Low severity or heuristic notes. They do not change the integrity score.
                </p>
                <ul className="space-y-2">
                  {minorNotes.map((note) => (
                    <li key={note.id}>
                      <button
                        type="button"
                        onClick={() => onSelectFinding(note.id, note.page)}
                        className="block w-full cursor-pointer rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-3 text-left text-xs transition-colors hover:border-[var(--accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                      >
                        <span className="flex items-center justify-between gap-2">
                          <span className="font-medium text-[var(--text-primary)]">{note.title}</span>
                          {note.page ? <span className={TAG}>p. {note.page}</span> : null}
                        </span>
                        <span className="mt-1 block leading-relaxed text-[var(--text-secondary)]">
                          {note.what_it_means || note.explanation}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              </Accordion.Content>
            </Accordion.Item>
          </Accordion.Root>
        )}
      </div>
    </div>
  );
}
