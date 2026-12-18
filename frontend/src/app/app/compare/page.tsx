"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  GitCompare,
  Plus,
  Loader2,
  Trash2,
  ArrowRight,
  AlertTriangle,
  FileText,
  Clock,
  Layers,
} from "lucide-react";

import { api, type ComparisonSummaryItem } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import { ComparePickerDialog } from "@/components/compare-picker-dialog";

export const dynamic = "force-dynamic";

export default function CompareListPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [showPicker, setShowPicker] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["comparisons", "list"],
    queryFn: () => api.listComparisons(50, 0),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.deleteComparison(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["comparisons"] });
      setDeletingId(null);
    },
    onError: () => {
      setDeletingId(null);
    },
  });

  const handleDelete = (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (confirm("Delete this comparison? This action cannot be undone.")) {
      setDeletingId(id);
      deleteMutation.mutate(id);
    }
  };

  const comparisons: ComparisonSummaryItem[] = data?.items || [];

  return (
    <div className="min-h-[calc(100vh-3.5rem)] bg-[var(--bg-app)]">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
        {/* Header Section */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-6 border-b border-[var(--border-subtle)]">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[var(--accent)] mb-1">
              <Layers className="h-3.5 w-3.5" />
              <span>Version Intelligence</span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-[var(--text-primary)]">
              Document Comparisons
            </h1>
            <p className="mt-1 text-sm text-[var(--text-secondary)]">
              Deterministic clause alignment, renumbering tracking, and material change detection.
            </p>
          </div>

          <button
            onClick={() => setShowPicker(true)}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-[var(--accent)] px-4 py-2.5 text-xs font-semibold text-[var(--accent-fg)] shadow-sm hover:bg-[var(--accent-hover)] transition-colors active:translate-y-[1px] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
          >
            <Plus className="h-4 w-4" />
            <span>New Comparison</span>
          </button>
        </div>

        {/* Content Section */}
        <div className="mt-6">
          {isLoading ? (
            <div className="flex flex-col items-center justify-center py-20 text-center">
              <Loader2 className="h-8 w-8 animate-spin text-[var(--accent)] mb-3" />
              <p className="text-sm font-medium text-[var(--text-secondary)]">
                Loading saved comparisons...
              </p>
            </div>
          ) : isError ? (
            <div className="rounded-xl border border-red-200 dark:border-red-900/60 bg-red-50 dark:bg-red-950/40 p-6 text-center">
              <p className="text-sm font-medium text-red-700 dark:text-red-400">
                Failed to load comparisons: {(error as Error)?.message || "Unknown error"}
              </p>
            </div>
          ) : comparisons.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-[var(--border-subtle)] bg-[var(--bg-card)] p-12 text-center">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-[var(--accent)]/10 text-[var(--accent)] mb-4">
                <GitCompare className="h-6 w-6" />
              </div>
              <h2 className="text-base font-semibold text-[var(--text-primary)]">
                No comparisons yet
              </h2>
              <p className="mx-auto mt-1 max-w-md text-xs text-[var(--text-secondary)]">
                Pick two processed contract versions to analyze what changed, track renumbered sections, and inspect material modifications.
              </p>
              <div className="mt-6">
                <button
                  onClick={() => setShowPicker(true)}
                  className="inline-flex items-center gap-2 rounded-lg bg-[var(--accent)] px-4 py-2 text-xs font-semibold text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                >
                  <Plus className="h-4 w-4" />
                  <span>Start your first comparison</span>
                </button>
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {comparisons.map((comp) => {
                const counts = comp.counts || {
                  unchanged: 0,
                  modified: 0,
                  added: 0,
                  removed: 0,
                  moved: 0,
                  retitled: 0,
                  material_changes: 0,
                };
                return (
                  <div
                    key={comp.id}
                    onClick={() => router.push(`/app/compare/${comp.id}`)}
                    className="group relative flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-card)] p-5 shadow-sm hover:border-[var(--border-hover)] hover:shadow-md transition-all cursor-pointer"
                  >
                    <div>
                      {/* Top status bar */}
                      <div className="flex items-center justify-between text-xs text-[var(--text-muted)] mb-3">
                        <div className="flex items-center gap-1.5">
                          <Clock className="h-3 w-3" />
                          <span>{formatDate(comp.created_at)}</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                          {comp.too_different && (
                            <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 dark:bg-amber-950/60 border border-amber-200 dark:border-amber-900/60 px-2 py-0.5 text-[10px] font-medium text-amber-700 dark:text-amber-400">
                              <AlertTriangle className="h-2.5 w-2.5" />
                              <span>Diff &gt; 80%</span>
                            </span>
                          )}
                          <span className="rounded-full bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-900/60 px-2 py-0.5 text-[10px] font-medium text-emerald-700 dark:text-emerald-400">
                            {comp.status}
                          </span>
                        </div>
                      </div>

                      {/* Documents Compared */}
                      <div className="space-y-1.5">
                        <div className="flex items-center gap-2 text-xs font-semibold text-[var(--text-primary)]">
                          <FileText className="h-3.5 w-3.5 text-blue-500 shrink-0" />
                          <span className="truncate">{comp.doc_a_name}</span>
                        </div>
                        <div className="text-[10px] uppercase font-bold tracking-wider text-[var(--text-muted)] pl-5">
                          VS
                        </div>
                        <div className="flex items-center gap-2 text-xs font-semibold text-[var(--text-primary)]">
                          <FileText className="h-3.5 w-3.5 text-[var(--accent)] shrink-0" />
                          <span className="truncate">{comp.doc_b_name}</span>
                        </div>
                      </div>

                      {/* Metrics strip */}
                      <div className="mt-4 pt-3 border-t border-[var(--border-subtle)] grid grid-cols-3 gap-2 text-center">
                        <div className="rounded-lg bg-[var(--bg-card-muted)] p-2">
                          <div className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider">
                            Material
                          </div>
                          <div className="text-sm font-bold text-[var(--accent)] tabular-nums">
                            {counts.material_changes}
                          </div>
                        </div>
                        <div className="rounded-lg bg-[var(--bg-card-muted)] p-2">
                          <div className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider">
                            Modified
                          </div>
                          <div className="text-sm font-bold text-[var(--text-primary)] tabular-nums">
                            {counts.modified}
                          </div>
                        </div>
                        <div className="rounded-lg bg-[var(--bg-card-muted)] p-2">
                          <div className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider">
                            Moved
                          </div>
                          <div className="text-sm font-bold text-[var(--text-primary)] tabular-nums">
                            {counts.moved}
                          </div>
                        </div>
                      </div>
                    </div>

                    {/* Bottom actions */}
                    <div className="mt-5 flex items-center justify-between pt-3 border-t border-[var(--border-subtle)]">
                      <button
                        onClick={(e) => handleDelete(e, comp.id)}
                        disabled={deletingId === comp.id}
                        aria-label="Delete comparison"
                        className="rounded p-1 text-[var(--text-muted)] hover:text-red-600 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-red-600"
                      >
                        {deletingId === comp.id ? (
                          <Loader2 className="h-4 w-4 animate-spin text-red-600" />
                        ) : (
                          <Trash2 className="h-4 w-4" />
                        )}
                      </button>

                      <span className="inline-flex items-center gap-1 text-xs font-medium text-[var(--accent)] group-hover:translate-x-0.5 transition-transform">
                        <span>View Diff</span>
                        <ArrowRight className="h-3.5 w-3.5" />
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      <ComparePickerDialog
        open={showPicker}
        onOpenChange={setShowPicker}
      />
    </div>
  );
}
