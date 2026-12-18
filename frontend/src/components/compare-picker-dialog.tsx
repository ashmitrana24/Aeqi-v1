"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { GitCompare, Loader2, X, FileText, AlertCircle } from "lucide-react";
import * as Dialog from "@radix-ui/react-dialog";

import { api, type DocumentListItem } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import { Kicker, tactileButtonClasses } from "@/components/ui";

const SELECT =
  "h-10 w-full cursor-pointer rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] px-3 text-sm text-[var(--text-primary)] " +
  "focus:border-[var(--accent)] focus:outline-none focus:ring-1 focus:ring-[var(--accent)]";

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

  const otherDocs = completedDocs.filter((d) => d.id !== docAId);
  const noOtherVersion = !isLoadingDocs && Boolean(docAId) && otherDocs.length === 0;

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-stone-950/40 backdrop-blur-sm" />
        <Dialog.Content
          aria-describedby="compare-dialog-description"
          className="fixed left-1/2 top-1/2 z-50 w-[calc(100%-2rem)] max-w-lg -translate-x-1/2 -translate-y-1/2 rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] shadow-[0_16px_48px_rgba(12,10,9,0.18)] focus:outline-none"
        >
          <div className="flex items-start justify-between gap-3 border-b border-[var(--border-subtle)] px-6 py-4">
            <div>
              <Kicker>Compare</Kicker>
              <Dialog.Title className="mt-1 text-base font-semibold text-[var(--text-primary)]">
                Compare Document Versions
              </Dialog.Title>
            </div>
            <Dialog.Close asChild>
              <button
                type="button"
                aria-label="Close dialog"
                className="cursor-pointer rounded-xs p-1 text-[var(--text-muted)] transition-colors hover:text-[var(--text-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
              >
                <X className="size-4" aria-hidden="true" />
              </button>
            </Dialog.Close>
          </div>

          <div className="space-y-5 px-6 py-5">
            <p id="compare-dialog-description" className="text-sm leading-relaxed text-[var(--text-secondary)]">
              Pick two processed versions. Aeqi aligns clauses through renumbering and moves, then lists material changes.
            </p>

            {errorMsg && (
              <div role="alert" className="flex items-start gap-2 rounded-xs border border-red-200 bg-red-50 p-3 text-sm text-red-800 dark:border-red-800/60 dark:bg-red-950/40 dark:text-red-300">
                <AlertCircle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                <span>{errorMsg}</span>
              </div>
            )}

            <div>
              <label
                htmlFor="select-version-a"
                id="label-version-a"
                className="mb-1.5 flex items-center gap-2 font-mono text-[10.5px] font-semibold uppercase tracking-[1.2px] text-[var(--text-muted)]"
              >
                Version A <span className="font-normal normal-case tracking-normal text-[var(--text-muted)]">· older</span>
              </label>
              {currentDocId && currentDocName ? (
                <div
                  id="select-version-a"
                  role="textbox"
                  aria-readonly="true"
                  aria-labelledby="label-version-a"
                  className="flex h-10 items-center gap-2 rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-3 text-sm font-medium text-[var(--text-primary)]"
                >
                  <FileText className="size-3.5 shrink-0 text-[var(--text-muted)]" aria-hidden="true" />
                  <span className="truncate">{currentDocName}</span>
                </div>
              ) : (
                <select id="select-version-a" value={docAId} onChange={(e) => setDocAId(e.target.value)} className={SELECT}>
                  <option value="">Select version A…</option>
                  {completedDocs.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.filename} ({formatDate(d.uploaded_at)})
                    </option>
                  ))}
                </select>
              )}
            </div>

            <div>
              <label
                htmlFor="select-version-b"
                className="mb-1.5 flex items-center gap-2 font-mono text-[10.5px] font-semibold uppercase tracking-[1.2px] text-[var(--text-muted)]"
              >
                <span className="text-[var(--accent)]">Version B</span> <span className="font-normal normal-case tracking-normal text-[var(--text-muted)]">· newer</span>
              </label>
              {isLoadingDocs ? (
                <p className="flex h-10 items-center gap-2 text-sm text-[var(--text-muted)]" role="status">
                  <Loader2 className="size-3.5 animate-spin text-[var(--accent)]" aria-hidden="true" />
                  Loading processed documents…
                </p>
              ) : noOtherVersion ? (
                <p className="rounded-xs border border-dashed border-[var(--border-hover)] px-3 py-2.5 text-sm text-[var(--text-secondary)]">
                  No other processed document yet. Upload the other version first, then compare.
                </p>
              ) : (
                <select id="select-version-b" value={docBId} onChange={(e) => setDocBId(e.target.value)} className={SELECT}>
                  <option value="">Select version B…</option>
                  {otherDocs.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.filename} ({formatDate(d.uploaded_at)})
                    </option>
                  ))}
                </select>
              )}
            </div>
          </div>

          <div className="flex items-center justify-end gap-2 border-t border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-6 py-3">
            <Dialog.Close asChild>
              <button type="button" className={tactileButtonClasses("secondary", "sm")}>
                Cancel
              </button>
            </Dialog.Close>
            <button
              type="button"
              onClick={handleStartCompare}
              disabled={!docAId || !docBId || docAId === docBId || compareMutation.isPending}
              className={tactileButtonClasses("primary", "sm")}
            >
              {compareMutation.isPending ? (
                <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />
              ) : (
                <GitCompare className="size-3.5" aria-hidden="true" />
              )}
              {compareMutation.isPending ? "Comparing…" : "Compare Versions"}
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
