"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  GitCompare,
  Plus,
  Loader2,
  Trash2,
  ArrowRight,
  AlertTriangle,
} from "lucide-react";

import { api, type ComparisonSummaryItem } from "@/lib/api";
import { cn, formatDate } from "@/lib/utils";
import { ComparePickerDialog } from "@/components/compare-picker-dialog";
import { DeleteDialog } from "@/components/delete-dialog";
import { EmptyState, Kicker, TactileButton } from "@/components/ui";

const STATUS_STYLE: Record<string, string> = {
  completed: "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/40 dark:text-emerald-300",
  failed: "border-red-200 bg-red-50 text-red-800 dark:border-red-800/60 dark:bg-red-950/40 dark:text-red-300",
};
const STATUS_PENDING = "border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-800/60 dark:bg-amber-950/40 dark:text-amber-300";

export const dynamic = "force-dynamic";

export default function CompareListPage() {
  const queryClient = useQueryClient();
  const [showPicker, setShowPicker] = useState(false);
  const [pendingDelete, setPendingDelete] = useState<ComparisonSummaryItem | null>(null);

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["comparisons", "list"],
    queryFn: () => api.listComparisons(50, 0),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.deleteComparison(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["comparisons"] });
      setPendingDelete(null);
    },
  });

  const comparisons: ComparisonSummaryItem[] = data?.items || [];

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8 sm:px-6 sm:py-10">
      <div className="mb-6 flex flex-col gap-4 sm:mb-8 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <Kicker>Compare</Kicker>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[var(--text-primary)] sm:text-3xl">Document comparisons</h1>
          <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[var(--text-secondary)]">
            Line up two versions of a contract. Aeqi follows renumbered and moved clauses and reports only material
            changes.
          </p>
        </div>
        <TactileButton onClick={() => setShowPicker(true)}>
          <Plus className="size-4" aria-hidden="true" />
          New comparison
        </TactileButton>
      </div>

      {isLoading ? (
        <div className="flex min-h-[200px] items-center justify-center rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)]">
          <Loader2 className="size-5 animate-spin text-[var(--text-muted)]" aria-label="Loading comparisons" />
        </div>
      ) : isError ? (
        <div role="alert" className="rounded-xs border border-red-200 bg-red-50 p-6 text-center text-sm text-red-800 dark:border-red-800/60 dark:bg-red-950/40 dark:text-red-300">
          Failed to load comparisons: {(error as Error)?.message || "Unknown error"}
        </div>
      ) : comparisons.length === 0 ? (
        <EmptyState
          icon={<GitCompare className="size-5" />}
          title="No comparisons yet"
          description="Pick two processed versions of a contract to see what changed, which clauses moved, and which changes matter."
          action={
            <TactileButton size="sm" onClick={() => setShowPicker(true)}>
              <Plus className="size-3.5" aria-hidden="true" />
              Start your first comparison
            </TactileButton>
          }
        />
      ) : (
        <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {comparisons.map((comp) => {
            const counts = comp.counts || { modified: 0, moved: 0, material_changes: 0 };
            return (
              <li key={comp.id} className="group relative">
                <Link
                  href={`/app/compare/${comp.id}`}
                  className="flex h-full flex-col rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] transition-colors hover:border-[var(--border-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]"
                >
                  <div className="flex items-center justify-between gap-2 border-b border-[var(--border-subtle)] px-5 py-2.5">
                    <span className="font-mono text-[11px] tabular-nums text-[var(--text-muted)]">{formatDate(comp.created_at)}</span>
                    <span className="flex items-center gap-1.5">
                      {comp.too_different && (
                        <span className="inline-flex items-center gap-1 rounded-xs border border-amber-200 bg-amber-50 px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-amber-800 dark:border-amber-800/60 dark:bg-amber-950/40 dark:text-amber-300" title="More than 80% of clauses differ">
                          <AlertTriangle className="size-3" aria-hidden="true" />
                          Very different
                        </span>
                      )}
                      <span className={cn("rounded-xs border px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider", STATUS_STYLE[comp.status] ?? STATUS_PENDING)}>
                        {comp.status === "completed" ? "Ready" : comp.status}
                      </span>
                    </span>
                  </div>

                  <div className="flex-1 space-y-1 px-5 py-4">
                    <p className="flex items-center gap-2 text-sm font-medium text-[var(--text-primary)]">
                      <span className="w-4 shrink-0 font-mono text-[11px] text-[var(--text-muted)]">A</span>
                      <span className="truncate">{comp.doc_a_name}</span>
                    </p>
                    <p className="flex items-center gap-2 text-sm font-medium text-[var(--text-primary)]">
                      <span className="w-4 shrink-0 font-mono text-[11px] text-[var(--accent)]">B</span>
                      <span className="truncate">{comp.doc_b_name}</span>
                    </p>
                  </div>

                  <dl className="grid grid-cols-3 gap-px border-t border-[var(--border-subtle)] bg-[var(--border-subtle)]">
                    {([
                      ["Material", counts.material_changes, true],
                      ["Modified", counts.modified, false],
                      ["Moved", counts.moved, false],
                    ] as const).map(([label, value, strong]) => (
                      <div key={label} className="bg-[var(--bg-card)] px-3 py-2.5">
                        <dt className="font-mono text-[10px] uppercase tracking-[1.2px] text-[var(--text-muted)]">{label}</dt>
                        <dd className={cn("mt-0.5 font-mono text-lg tabular-nums", strong ? "text-[var(--accent)]" : "text-[var(--text-primary)]")}>
                          {value}
                        </dd>
                      </div>
                    ))}
                  </dl>

                  <div className="flex items-center justify-end border-t border-[var(--border-subtle)] px-5 py-2.5">
                    <span className="inline-flex items-center gap-1 font-mono text-[11px] uppercase tracking-wider text-[var(--accent)]">
                      View changes
                      <ArrowRight className="size-3.5 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
                    </span>
                  </div>
                </Link>

                <button
                  type="button"
                  onClick={() => setPendingDelete(comp)}
                  aria-label={`Delete comparison of ${comp.doc_a_name} and ${comp.doc_b_name}`}
                  className="absolute bottom-1.5 left-3 cursor-pointer rounded-xs p-1.5 text-[var(--text-muted)] transition-colors hover:text-red-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)] dark:hover:text-red-400"
                >
                  <Trash2 className="size-4" aria-hidden="true" />
                </button>
              </li>
            );
          })}
        </ul>
      )}

      <ComparePickerDialog open={showPicker} onOpenChange={setShowPicker} />

      <DeleteDialog
        open={pendingDelete !== null}
        onOpenChange={(open) => !open && setPendingDelete(null)}
        onConfirm={() => pendingDelete && deleteMutation.mutate(pendingDelete.id)}
        isDeleting={deleteMutation.isPending}
        title="Delete comparison"
        description="This removes the saved comparison. Both documents stay in your library."
      />
    </div>
  );
}
