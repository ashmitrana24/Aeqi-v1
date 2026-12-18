"use client";

import React, { useState, useMemo } from "react";
import { Search, FileText, Sparkles } from "lucide-react";
import { EmptyState, Kicker } from "@/components/ui";
import { cn } from "@/lib/utils";

const PREVIEW_CHARS = 160;
const CHIP =
  "cursor-pointer rounded-xs border px-2 py-1 font-mono text-[10.5px] uppercase tracking-wider transition-colors " +
  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[var(--accent)]";
const CHIP_ON = "border-[var(--text-primary)] bg-[var(--text-primary)] text-[var(--bg-card)]";
const CHIP_OFF = "border-[var(--border-subtle)] bg-[var(--bg-card)] text-[var(--text-muted)] hover:border-[var(--border-hover)] hover:text-[var(--text-primary)]";

/** Collapsed single-line preview; adds an ellipsis only when text was cut. */
export function clausePreview(text: string | null | undefined): string {
  const flat = (text || "").replace(/\s+/g, " ").trim();
  return flat.length > PREVIEW_CHARS ? `${flat.slice(0, PREVIEW_CHARS).trimEnd()}…` : flat;
}
import type { ClauseResponse } from "@/lib/api";

interface ClausesTabProps {
  clauses: ClauseResponse[];
  onSelectPage: (page: number) => void;
  onAskAboutClause?: (clause: ClauseResponse) => void;
  isAskAvailable?: boolean;
  isUserVerified?: boolean;
}

export function ClausesTab({
  clauses,
  onSelectPage,
  onAskAboutClause,
  isAskAvailable = true,
  isUserVerified = true,
}: ClausesTabProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedLabel, setSelectedLabel] = useState<string | null>(null);

  // Discover all unique labels present across document clauses
  const availableLabels = useMemo(() => {
    const set = new Set<string>();
    clauses.forEach((c) => {
      c.labels?.forEach((l) => {
        if (l.label) set.add(l.label);
      });
    });
    return Array.from(set).sort();
  }, [clauses]);

  // Filter clauses by search query and selected label
  const filteredClauses = useMemo(() => {
    const q = searchQuery.toLowerCase().trim();
    return clauses.filter((c) => {
      if (selectedLabel) {
        const hasLabel = c.labels?.some((l) => l.label === selectedLabel);
        if (!hasLabel) return false;
      }
      if (q) {
        const matchHeading = c.heading?.toLowerCase().includes(q);
        const matchText = c.text?.toLowerCase().includes(q);
        const matchNumber = c.clause_id?.toLowerCase().includes(q);
        if (!matchHeading && !matchText && !matchNumber) return false;
      }
      return true;
    });
  }, [clauses, searchQuery, selectedLabel]);

  return (
    <div className="flex h-full flex-col">
      <div className="space-y-2.5 border-b border-[var(--border-subtle)] bg-[var(--bg-card)] px-4 py-3">
        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 size-3.5 -translate-y-1/2 text-[var(--text-muted)]" aria-hidden="true" />
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search clauses or headings..."
            aria-label="Search clauses"
            className="h-9 w-full rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card-muted)] pl-8 pr-3 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none focus:ring-1 focus:ring-[var(--accent)]"
          />
        </div>

        {availableLabels.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Filter by clause type">
            <Kicker className="mr-1">Type</Kicker>
            <button
              type="button"
              aria-pressed={selectedLabel === null}
              onClick={() => setSelectedLabel(null)}
              className={cn(CHIP, selectedLabel === null ? CHIP_ON : CHIP_OFF)}
            >
              All <span className="tabular-nums">{clauses.length}</span>
            </button>
            {availableLabels.map((label) => (
              <button
                key={label}
                type="button"
                aria-pressed={selectedLabel === label}
                onClick={() => setSelectedLabel(selectedLabel === label ? null : label)}
                className={cn(CHIP, selectedLabel === label ? CHIP_ON : CHIP_OFF)}
              >
                {label.replace(/_/g, " ")}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        <p className="sr-only" role="status" aria-live="polite">
          {filteredClauses.length} of {clauses.length} clauses shown
        </p>
        {filteredClauses.length === 0 && (
          <EmptyState
            icon={<FileText className="size-5" />}
            title="No clauses found"
            description="Try another search, or clear the type filter."
          />
        )}

        <ul className="space-y-2" aria-label="Clauses">
          {filteredClauses.map((c) => {
            const preview = clausePreview(c.text);
            const labelsToShow = (c.labels || []).slice(0, 3);
            const page = c.page_start ?? null;
            const select = () => page && onSelectPage(page);

            return (
              <li
                key={c.clause_id || c.order_idx}
                tabIndex={page ? 0 : -1}
                onClick={select}
                onKeyDown={(e) => {
                  if (e.target !== e.currentTarget) return;
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    select();
                  }
                }}
                className={cn(
                  "group rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-3.5 transition-colors",
                  page && "cursor-pointer hover:border-[var(--border-hover)]",
                  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]",
                )}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex min-w-0 items-baseline gap-2">
                    <span className="shrink-0 font-mono text-xs font-semibold text-[var(--accent)]">
                      {c.clause_id ? `§ ${c.clause_id}` : `¶ ${c.order_idx + 1}`}
                    </span>
                    <h3 className="text-sm font-semibold text-[var(--text-primary)]">{c.heading || "Untitled section"}</h3>
                  </div>
                  {page && (
                    <span className="shrink-0 rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-1.5 py-0.5 font-mono text-[10.5px] tabular-nums text-[var(--text-muted)]">
                      p. {page}
                    </span>
                  )}
                </div>

                {labelsToShow.length > 0 && (
                  <ul className="mt-2 flex flex-wrap items-center gap-1.5" aria-label="Clause types">
                    {labelsToShow.map((l, i) => (
                      <li
                        key={i}
                        className="rounded-xs border border-[var(--border-subtle)] px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-[var(--text-secondary)]"
                      >
                        {l.label.replace(/_/g, " ")}
                      </li>
                    ))}
                  </ul>
                )}

                {preview && <p className="mt-2 line-clamp-2 text-xs leading-relaxed text-[var(--text-secondary)]">{preview}</p>}

                {onAskAboutClause && (
                  <div className="mt-3 flex justify-end border-t border-[var(--border-subtle)] pt-2.5">
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onAskAboutClause(c);
                      }}
                      disabled={!isAskAvailable || !isUserVerified}
                      title={
                        !isUserVerified
                          ? "Email verification required to use the assistant"
                          : !isAskAvailable
                            ? "Assistant is currently unavailable"
                            : `Explain clause ${c.clause_id || c.heading} in plain English`
                      }
                      aria-label="Explain in plain English"
                      className="inline-flex cursor-pointer items-center gap-1 rounded-xs border border-[var(--accent)]/30 bg-[var(--accent-subtle)] px-2 py-1 text-xs font-medium text-[var(--accent)] transition-colors hover:border-[var(--accent)] disabled:cursor-not-allowed disabled:opacity-40 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[var(--accent)]"
                    >
                      <Sparkles className="size-3" aria-hidden="true" />
                      Explain in plain English
                    </button>
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}
