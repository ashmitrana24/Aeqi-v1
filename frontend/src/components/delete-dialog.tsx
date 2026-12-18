"use client";

import React from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { AlertTriangle, Loader2, Trash2, X } from "lucide-react";
import { tactileButtonClasses } from "@/components/ui";

interface DeleteDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onConfirm: () => void;
  documentTitle?: string;
  isDeleting?: boolean;
  /** Dialog heading. Defaults to "Delete document". */
  title?: string;
  /** Body text. Defaults to the document-deletion warning naming `documentTitle`. */
  description?: React.ReactNode;
}

export function DeleteDialog({
  open,
  onOpenChange,
  onConfirm,
  documentTitle,
  isDeleting = false,
  title = "Delete document",
  description,
}: DeleteDialogProps) {
  return (
    <Dialog.Root open={open} onOpenChange={(next) => !isDeleting && onOpenChange(next)}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-stone-950/40 backdrop-blur-sm" />
        <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-[calc(100%-2rem)] max-w-md -translate-x-1/2 -translate-y-1/2 rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] shadow-[0_16px_48px_rgba(12,10,9,0.18)] focus:outline-none">
          <div className="flex items-start gap-4 p-6">
            <div
              aria-hidden="true"
              className="flex size-9 shrink-0 items-center justify-center rounded-xs border border-red-200 bg-red-50 text-red-700 dark:border-red-800/60 dark:bg-red-950/40 dark:text-red-400"
            >
              <AlertTriangle className="size-4" />
            </div>
            <div className="min-w-0 flex-1">
              <Dialog.Title className="text-base font-semibold text-[var(--text-primary)]">{title}</Dialog.Title>
              <Dialog.Description className="mt-2 text-sm leading-relaxed text-[var(--text-secondary)]">
                {description ?? (
                  <>
                    Are you sure you want to delete{" "}
                    <strong className="break-words font-medium text-[var(--text-primary)]">
                      {documentTitle || "this document"}
                    </strong>
                    ? All analysis results, findings, and the stored file will be permanently removed.
                  </>
                )}
              </Dialog.Description>
            </div>
            <Dialog.Close asChild>
              <button
                type="button"
                disabled={isDeleting}
                className="cursor-pointer rounded-xs p-1 text-[var(--text-muted)] transition-colors hover:text-[var(--text-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                aria-label="Close"
              >
                <X className="size-4" aria-hidden="true" />
              </button>
            </Dialog.Close>
          </div>

          <div className="flex justify-end gap-2 border-t border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-6 py-3">
            <Dialog.Close asChild>
              <button type="button" disabled={isDeleting} className={tactileButtonClasses("secondary", "sm")}>
                Cancel
              </button>
            </Dialog.Close>
            <button
              type="button"
              data-testid="confirm-delete-btn"
              onClick={onConfirm}
              disabled={isDeleting}
              className={tactileButtonClasses("danger", "sm")}
            >
              {isDeleting ? <Loader2 className="size-3.5 animate-spin" aria-hidden="true" /> : <Trash2 className="size-3.5" aria-hidden="true" />}
              {isDeleting ? "Deleting…" : "Delete"}
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
