"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { GitCompare, Loader2, X, FileText, AlertCircle } from "lucide-react";
import * as Dialog from "@radix-ui/react-dialog";

import { api, type DocumentListItem } from "@/lib/api";
import { formatDate } from "@/lib/utils";

interface ComparePickerDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  currentDocId?: string;
  currentDocName?: string;
}

export function ComparePickerDialog({
  open,
  onOpenChange,
  currentDocId,
  currentDocName,
}: ComparePickerDialogProps) {
  const router = useRouter();
  const queryClient = useQueryClient();

  const [docAId, setDocAId] = useState<string>(currentDocId || "");
  const [prevDocId, setPrevDocId] = useState<string | undefined>(currentDocId);
  if (currentDocId !== prevDocId) {
    setPrevDocId(currentDocId);
    setDocAId(currentDocId || "");
  }
  const [docBId, setDocBId] = useState<string>("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Load user's documents
  const { data: docsData, isLoading: isLoadingDocs } = useQuery({
    queryKey: ["documents", "list", "completed"],
    queryFn: () => api.getDocuments({ limit: 100, offset: 0, status: "succeeded" }),
    enabled: open,
  });

  const completedDocs: DocumentListItem[] = docsData?.items || [];

  const compareMutation = useMutation({
    mutationFn: async () => {
      if (!docAId || !docBId) {
        throw new Error("Please select two documents to compare.");
      }
      if (docAId === docBId) {
        throw new Error("Cannot compare a document to itself.");
      }
      return api.createComparison(docAId, docBId);
    },
    onSuccess: (comp) => {
      queryClient.invalidateQueries({ queryKey: ["comparisons"] });
      onOpenChange(false);
      router.push(`/app/compare/${comp.id}`);
    },
    onError: (err: unknown) => {
      const errorObj = err as { detail?: string; message?: string };
      setErrorMsg(errorObj?.detail || errorObj?.message || "Failed to initiate comparison.");
    },
  });

  const handleStartCompare = () => {
    setErrorMsg(null);
    compareMutation.mutate();
  };

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/50 backdrop-blur-sm animate-in fade-in duration-200" />
        <Dialog.Content
          aria-describedby="compare-dialog-description"
          className="fixed left-1/2 top-1/2 z-50 w-full max-w-lg -translate-x-1/2 -translate-y-1/2 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-card)] p-6 shadow-xl animate-in zoom-in-95 duration-200 focus:outline-none"
        >
          <div className="flex items-center justify-between pb-4 border-b border-[var(--border-subtle)]">
            <div className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--accent)]/10 text-[var(--accent)]">
                <GitCompare className="h-4 w-4" />
              </div>
              <Dialog.Title className="text-base font-semibold text-[var(--text-primary)]">
                Compare Document Versions
              </Dialog.Title>
            </div>
            <Dialog.Close asChild>
              <button
                aria-label="Close dialog"
                className="rounded-lg p-1 text-[var(--text-muted)] hover:bg-[var(--bg-card-muted)] hover:text-[var(--text-primary)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
              >
                <X className="h-4 w-4" />
              </button>
            </Dialog.Close>
          </div>

          <p id="compare-dialog-description" className="mt-3 text-xs text-[var(--text-secondary)]">
            Select two processed contracts to identify modifications, clause renumbering, and material differences.
          </p>

          {errorMsg && (
            <div className="mt-4 rounded-lg border border-red-200 dark:border-red-900/60 bg-red-50 dark:bg-red-950/40 p-3 text-xs text-red-700 dark:text-red-400 flex items-start gap-2">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{errorMsg}</span>
            </div>
          )}

          <div className="mt-5 space-y-4">
            {/* Version A Selector */}
            <div>
              <label htmlFor="select-version-a" className="block text-xs font-medium text-[var(--text-secondary)] mb-1.5">
                Version A (Baseline / Older Version)
              </label>
              {currentDocId && currentDocName ? (
                <div className="flex items-center gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-3 py-2 text-xs font-medium text-[var(--text-primary)]">
                  <FileText className="h-3.5 w-3.5 text-[var(--text-muted)] shrink-0" />
                  <span className="truncate">{currentDocName}</span>
                </div>
              ) : (
                <select
                  id="select-version-a"
                  value={docAId}
                  onChange={(e) => setDocAId(e.target.value)}
                  className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-card)] px-3 py-2 text-xs text-[var(--text-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                >
                  <option value="">Select Version A...</option>
                  {completedDocs.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.filename} ({formatDate(d.uploaded_at)})
                    </option>
                  ))}
                </select>
              )}
            </div>

            {/* Version B Selector */}
            <div>
              <label htmlFor="select-version-b" className="block text-xs font-medium text-[var(--text-secondary)] mb-1.5">
                Version B (Modified / Newer Version)
              </label>
              {isLoadingDocs ? (
                <div className="flex items-center gap-2 py-2 text-xs text-[var(--text-muted)]">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-[var(--accent)]" />
                  <span>Loading available completed documents...</span>
                </div>
              ) : (
                <select
                  id="select-version-b"
                  value={docBId}
                  onChange={(e) => setDocBId(e.target.value)}
                  className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-card)] px-3 py-2 text-xs text-[var(--text-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                >
                  <option value="">Select Version B...</option>
                  {completedDocs
                    .filter((d) => d.id !== docAId)
                    .map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.filename} ({formatDate(d.uploaded_at)})
                      </option>
                    ))}
                </select>
              )}
            </div>
          </div>

          <div className="mt-6 flex items-center justify-end gap-3 pt-4 border-t border-[var(--border-subtle)]">
            <Dialog.Close asChild>
              <button
                type="button"
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-card)] px-3 py-1.5 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-card-muted)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
              >
                Cancel
              </button>
            </Dialog.Close>
            <button
              type="button"
              onClick={handleStartCompare}
              disabled={!docAId || !docBId || compareMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--accent)] px-3.5 py-1.5 text-xs font-medium text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] transition-colors disabled:opacity-50 disabled:pointer-events-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
            >
              {compareMutation.isPending ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  <span>Comparing...</span>
                </>
              ) : (
                <>
                  <GitCompare className="h-3.5 w-3.5" />
                  <span>Compare Versions</span>
                </>
              )}
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
