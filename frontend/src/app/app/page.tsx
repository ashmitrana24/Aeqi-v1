"use client";

import React, { useState, useRef } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  UploadCloud,
  FileText,
  AlertCircle,
  MoreVertical,
  Trash2,
  ExternalLink,
  RefreshCw,
  FolderOpen,
  Mail,
  CheckCircle2,
  Loader2,
} from "lucide-react";
import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import { api, type DocumentListItem } from "@/lib/api";
import { cn, formatBytes, formatDate } from "@/lib/utils";
import { RiskBadge } from "@/components/risk-badge";
import { DeleteDialog } from "@/components/delete-dialog";
import { EmptyState, Frame, Kicker, TactileButton } from "@/components/ui";

const MAX_FILE_SIZE = 25 * 1024 * 1024; // 25 MB

/** Job states that are still moving; the list polls while any document is in one. */
const IN_PROGRESS = new Set(["queued", "running", "retry_wait"]);

const STATUS_LABEL: Record<string, string> = {
  queued: "Queued",
  running: "Analysing",
  retry_wait: "Retrying",
  succeeded: "Complete",
  dead: "Failed",
};

const STATUS_STYLE: Record<string, string> = {
  succeeded: "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/40 dark:text-emerald-300",
  dead: "border-red-200 bg-red-50 text-red-800 dark:border-red-800/60 dark:bg-red-950/40 dark:text-red-300",
};
const STATUS_STYLE_PENDING =
  "border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-800/60 dark:bg-amber-950/40 dark:text-amber-300";

const SEVERITY_COUNTS = [
  { key: "critical", label: "critical", dot: "bg-[var(--sev-critical)]" },
  { key: "high", label: "high", dot: "bg-[var(--sev-high)]" },
  { key: "medium", label: "medium", dot: "bg-[var(--sev-medium)]" },
  { key: "low", label: "low", dot: "bg-[var(--sev-low)]" },
] as const;

const MENU_ITEM =
  "flex cursor-pointer items-center gap-2 rounded-xs px-2.5 py-1.5 outline-none select-none data-[highlighted]:bg-[var(--bg-card-muted)]";

const SAMPLES = [
  {
    id: "clean",
    name: "Clean Contract",
    filename: "clean_consulting_agreement.pdf",
    description: "Standard consulting contract with zero integrity findings",
  },
  {
    id: "amount_date",
    name: "Amount & Date Discrepancy",
    filename: "amount_and_date_discrepancy.pdf",
    description: "Numeric vs written words mismatch and chronological date conflicts",
  },
  {
    id: "edited",
    name: "Edited PDF Contract",
    filename: "post_creation_edited_contract.pdf",
    description: "Post-creation modification with revisions and hidden text",
  },
];

export default function HomePage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [dragActive, setDragActive] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<string | null>(null);

  // Duplicate upload state
  const [duplicateInfo, setDuplicateInfo] = useState<{ documentId: string; message: string } | null>(null);

  // Resend verification email state
  const [resendStatus, setResendStatus] = useState<string | null>(null);
  const [isResending, setIsResending] = useState(false);

  // Delete modal state
  const [deleteDoc, setDeleteDoc] = useState<DocumentListItem | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  // Query current user profile & verification status
  const { data: currentUser } = useQuery({
    queryKey: ["currentUser"],
    queryFn: () => api.getCurrentUser(),
    retry: false,
  });

  const isUnverified = currentUser && !currentUser.email_verified;

  // Query recent documents
  const {
    data: docsData,
    isLoading: isDocsLoading,
    isError: isDocsError,
    error: docsError,
    refetch: refetchDocs,
  } = useQuery({
    queryKey: ["documents"],
    queryFn: () => api.getDocuments({ limit: 50 }),
    refetchInterval: (query) => {
      // Poll while any document is queued or running
      const items = query.state.data?.items || [];
      const hasPending = items.some((it) => IN_PROGRESS.has(it.status));
      return hasPending ? 2000 : false;
    },
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => api.uploadDocument(file),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      setIsUploading(false);
      setUploadProgress(null);
      if (data.deduplicated) {
        setDuplicateInfo({
          documentId: data.document_id,
          message: "You already uploaded this file",
        });
      } else {
        router.push(`/app/documents/${data.document_id}`);
      }
    },
    onError: (err: unknown) => {
      setIsUploading(false);
      setUploadProgress(null);
      if (err && typeof err === "object" && "error" in err && (err as { error: string }).error === "email_not_verified") {
        setUploadError("Email verification required. Please verify your email before uploading contracts.");
      } else {
        const msg = err instanceof Error ? err.message : "Failed to upload file";
        setUploadError(msg);
      }
    },
  });

  const handleFile = async (file: File) => {
    setUploadError(null);
    setDuplicateInfo(null);

    if (isUnverified) {
      setUploadError("Email verification required. Please verify your email before uploading contracts.");
      return;
    }

    // Client-side validation
    if (!file.name.toLowerCase().endsWith(".pdf") && file.type !== "application/pdf") {
      setUploadError("Only PDF documents are supported (.pdf).");
      return;
    }

    if (file.size > MAX_FILE_SIZE) {
      setUploadError(`File exceeds maximum size limit of 25 MB (${formatBytes(file.size)}).`);
      return;
    }

    setIsUploading(true);
    setUploadProgress(`Uploading ${file.name}...`);
    uploadMutation.mutate(file);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (isUnverified) return;

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!isUnverified) setDragActive(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
  };

  const loadSample = async (sampleFilename: string) => {
    if (isUnverified) {
      setUploadError("Email verification required. Please verify your email before uploading contracts.");
      return;
    }
    setUploadError(null);
    setDuplicateInfo(null);
    setIsUploading(true);
    setUploadProgress(`Loading sample: ${sampleFilename}...`);

    try {
      const res = await fetch(`/samples/${sampleFilename}`);
      if (!res.ok) {
        throw new Error(`Failed to load sample asset (${res.status})`);
      }
      const blob = await res.blob();
      const file = new File([blob], sampleFilename, { type: "application/pdf" });
      uploadMutation.mutate(file);
    } catch (err: unknown) {
      setIsUploading(false);
      setUploadProgress(null);
      const msg = err instanceof Error ? err.message : "Error loading sample contract";
      setUploadError(msg);
    }
  };

  const handleResendVerification = async () => {
    if (!currentUser?.email) return;
    setIsResending(true);
    setResendStatus(null);
    try {
      await api.resendVerification(currentUser.email);
      setResendStatus("Verification email sent. Please check your inbox.");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to resend verification email.";
      setResendStatus(msg);
    } finally {
      setIsResending(false);
    }
  };

  const confirmDelete = async () => {
    if (!deleteDoc) return;
    setIsDeleting(true);
    try {
      await api.deleteDocument(deleteDoc.id);
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      setDeleteDoc(null);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Error deleting document";
      setUploadError(msg);
    } finally {
      setIsDeleting(false);
    }
  };

  const items = docsData?.items || [];
  const uploadDisabled = Boolean(isUnverified || isUploading);

  const openFilePicker = () => {
    if (!uploadDisabled) fileInputRef.current?.click();
  };

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8 sm:px-6 sm:py-10">
      {/* Unverified email */}
      {isUnverified && (
        <div
          role="alert"
          aria-live="polite"
          className="mb-6 rounded-xs border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-800/60 dark:bg-amber-950/40 dark:text-amber-200"
        >
          <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
            <div className="flex items-start gap-2.5">
              <Mail className="mt-0.5 size-4 shrink-0 text-amber-700 dark:text-amber-400" aria-hidden="true" />
              <div>
                <p className="font-semibold text-amber-950 dark:text-amber-100">Verify your email address</p>
                <p className="mt-0.5 text-xs text-amber-800 sm:text-sm dark:text-amber-300">
                  Upload and analysis stay off until you verify{" "}
                  <strong className="font-medium">{currentUser?.email}</strong>.
                </p>
              </div>
            </div>
            <TactileButton variant="secondary" size="sm" onClick={handleResendVerification} disabled={isResending}>
              {isResending ? "Sending…" : "Resend verification link"}
            </TactileButton>
          </div>
          {resendStatus && <p className="mt-2 pl-6.5 font-mono text-xs">{resendStatus}</p>}
        </div>
      )}

      {/* Page heading */}
      <div className="mb-6 sm:mb-8">
        <Kicker>Documents</Kicker>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[var(--text-primary)] sm:text-3xl">
          Review contracts for tampering, contradictions and key terms
        </h1>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[var(--text-secondary)]">
          Upload a PDF. Aeqi checks the file for tampering, the text for contradictions, and pulls out key
          terms, each with the evidence on the page.
        </p>
      </div>

      {/* Upload + samples */}
      <div className="mb-10 grid gap-4 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="flex flex-col">
          <div
            role="button"
            tabIndex={uploadDisabled ? -1 : 0}
            aria-disabled={uploadDisabled}
            aria-label={isUnverified ? "Upload a contract PDF (verify your email first)" : "Upload a contract PDF"}
            onClick={openFilePicker}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                openFilePicker();
              }
            }}
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            data-testid="upload-dropzone"
            className={cn(
              "group relative flex min-h-[248px] flex-1 flex-col items-center justify-center rounded-xs border border-dashed p-8 text-center transition-colors",
              "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]",
              isUnverified
                ? "cursor-not-allowed border-[var(--border-subtle)] bg-[var(--bg-card-muted)] opacity-70"
                : dragActive
                  ? "border-[var(--accent)] bg-[var(--accent-subtle)]"
                  : "cursor-pointer border-[var(--border-hover)] bg-[var(--bg-card)] hover:border-[var(--accent)]",
            )}
          >
            <span className="pointer-events-none absolute left-3 top-3 size-3 border-l border-t border-[var(--accent)]/60" aria-hidden="true" />
            <span className="pointer-events-none absolute right-3 top-3 size-3 border-r border-t border-[var(--accent)]/60" aria-hidden="true" />
            <span className="pointer-events-none absolute bottom-3 left-3 size-3 border-b border-l border-[var(--accent)]/60" aria-hidden="true" />
            <span className="pointer-events-none absolute bottom-3 right-3 size-3 border-b border-r border-[var(--accent)]/60" aria-hidden="true" />

            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,application/pdf"
              onChange={(e) => {
                if (e.target.files && e.target.files[0]) handleFile(e.target.files[0]);
                e.target.value = "";
              }}
              disabled={uploadDisabled}
              className="hidden"
              aria-label="Upload PDF Contract"
            />

            <div
              aria-hidden="true"
              className="mb-4 flex size-11 items-center justify-center rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] text-[var(--accent)] shadow-xs"
            >
              {isUploading ? <Loader2 className="size-5 animate-spin" /> : <UploadCloud className="size-5" />}
            </div>

            <p className="text-base font-medium text-[var(--text-primary)]" aria-live="polite">
              {isUploading ? uploadProgress : "Drop a contract PDF here"}
            </p>
            <p className="mt-1 text-sm text-[var(--text-secondary)]">
              {isUnverified ? "Verify your email to upload" : "or choose a file"}
            </p>
            <p className="mt-4 font-mono text-[10.5px] uppercase tracking-[1.4px] text-[var(--text-muted)]">
              PDF · up to 25 MB
            </p>
          </div>

          {duplicateInfo && (
            <div
              role="status"
              aria-live="polite"
              className="mt-3 flex flex-col justify-between gap-2.5 rounded-xs border border-[var(--accent)]/30 bg-[var(--accent-subtle)] p-3.5 text-sm text-[var(--text-primary)] sm:flex-row sm:items-center"
            >
              <div className="flex items-center gap-2.5">
                <CheckCircle2 className="size-4 shrink-0 text-[var(--accent)]" aria-hidden="true" />
                <span>
                  <strong className="font-semibold">{duplicateInfo.message}.</strong> It is already in your documents.
                </span>
              </div>
              <Link
                href={`/app/documents/${duplicateInfo.documentId}`}
                className="inline-flex shrink-0 items-center gap-1.5 font-medium text-[var(--accent)] underline underline-offset-2"
              >
                View existing document
                <ExternalLink className="size-3.5" aria-hidden="true" />
              </Link>
            </div>
          )}

          {uploadError && (
            <div
              role="alert"
              className="mt-3 flex items-center gap-2 rounded-xs border border-red-200 bg-red-50 p-3 text-sm text-red-800 dark:border-red-800/60 dark:bg-red-950/40 dark:text-red-300"
            >
              <AlertCircle className="size-4 shrink-0" aria-hidden="true" />
              <span>{uploadError}</span>
            </div>
          )}
        </div>

        <Frame kicker={<span className="inline-flex items-center gap-1.5"><FolderOpen className="size-3.5" aria-hidden="true" />Try a sample</span>} flush dots={false} aria-label="Sample contracts">
          <ul className="divide-y divide-[var(--border-subtle)]">
            {SAMPLES.map((sample) => (
              <li key={sample.id}>
                <button
                  type="button"
                  onClick={() => loadSample(sample.filename)}
                  disabled={uploadDisabled}
                  className="group flex w-full cursor-pointer items-start gap-3 px-5 py-3.5 text-left transition-colors hover:bg-[var(--bg-card-muted)] focus-visible:outline focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[var(--accent)] disabled:cursor-not-allowed disabled:opacity-60"
                >
                  <FileText className="mt-0.5 size-4 shrink-0 text-[var(--text-muted)] transition-colors group-hover:text-[var(--accent)]" aria-hidden="true" />
                  <span className="min-w-0">
                    <span className="block text-sm font-medium text-[var(--text-primary)]">{sample.name}</span>
                    <span className="mt-0.5 block text-xs leading-relaxed text-[var(--text-secondary)]">{sample.description}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </Frame>
      </div>

      {/* Documents */}
      <section aria-labelledby="documents-heading">
        <div className="mb-3 flex items-end justify-between gap-3">
          <div>
            <Kicker>Library</Kicker>
            <h2 id="documents-heading" className="mt-1.5 text-lg font-semibold text-[var(--text-primary)]">
              Your documents
              {items.length > 0 && (
                <span className="ml-2 font-mono text-sm font-normal tabular-nums text-[var(--text-muted)]">{items.length}</span>
              )}
            </h2>
          </div>
          <TactileButton variant="secondary" size="sm" onClick={() => refetchDocs()} aria-label="Refresh contract list">
            <RefreshCw className="size-3.5" aria-hidden="true" />
            Refresh
          </TactileButton>
        </div>

        {isDocsLoading ? (
          <div className="flex min-h-[160px] items-center justify-center rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)]">
            <Loader2 className="size-5 animate-spin text-[var(--text-muted)]" aria-label="Loading documents" />
          </div>
        ) : isDocsError ? (
          <div
            role="alert"
            className="rounded-xs border border-red-200 bg-red-50 p-6 text-center text-sm text-red-800 dark:border-red-800/60 dark:bg-red-950/40 dark:text-red-300"
          >
            {docsError instanceof Error ? docsError.message : "Failed to load contracts."}
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            icon={<FileText className="size-5" />}
            title="No contracts yet"
            description="Upload a PDF above, or try one of the samples to see a full report."
          />
        ) : (
          <div className="overflow-hidden rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)]">
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left">
                <thead>
                  <tr className="border-b border-[var(--border-subtle)] bg-[var(--bg-card-muted)] font-mono text-[10.5px] uppercase tracking-[1.4px] text-[var(--text-muted)]">
                    <th scope="col" className="px-4 py-2.5 font-semibold">Document</th>
                    <th scope="col" className="px-3 py-2.5 font-semibold">Uploaded</th>
                    <th scope="col" className="px-3 py-2.5 font-semibold">Status</th>
                    <th scope="col" className="px-3 py-2.5 font-semibold">Integrity</th>
                    <th scope="col" className="px-3 py-2.5 font-semibold">Findings</th>
                    <th scope="col" className="px-4 py-2.5 text-right font-semibold">
                      <span className="sr-only">Actions</span>
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-subtle)] text-sm">
                  {items.map((doc) => {
                    const inProgress = IN_PROGRESS.has(doc.status);
                    const counts = doc.finding_counts_by_severity;
                    return (
                      <tr
                        key={doc.id}
                        onClick={() => router.push(`/app/documents/${doc.id}`)}
                        className="group cursor-pointer transition-colors hover:bg-[var(--bg-card-muted)]"
                      >
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-2.5">
                            <FileText className="size-4 shrink-0 text-[var(--text-muted)] transition-colors group-hover:text-[var(--accent)]" aria-hidden="true" />
                            <div className="min-w-0 max-w-xs sm:max-w-md">
                              <Link
                                href={`/app/documents/${doc.id}`}
                                onClick={(e) => e.stopPropagation()}
                                className="block truncate font-medium text-[var(--text-primary)] rounded-xs focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                              >
                                {doc.filename}
                              </Link>
                              <span className="font-mono text-[11px] tabular-nums text-[var(--text-muted)]">
                                {formatBytes(doc.size)} · {doc.page_count ? `${doc.page_count} pp` : "pages unknown"}
                              </span>
                            </div>
                          </div>
                        </td>

                        <td className="whitespace-nowrap px-3 py-3 font-mono text-xs tabular-nums text-[var(--text-secondary)]">
                          {formatDate(doc.uploaded_at)}
                        </td>

                        <td className="whitespace-nowrap px-3 py-3">
                          <span
                            className={cn(
                              "inline-flex items-center gap-1.5 rounded-xs border px-1.5 py-0.5 font-mono text-[10.5px] uppercase tracking-wider",
                              STATUS_STYLE[doc.status] ?? STATUS_STYLE_PENDING,
                            )}
                          >
                            {inProgress ? (
                              <Loader2 className="size-3 animate-spin" aria-hidden="true" />
                            ) : (
                              <span className="size-1.5 rounded-full bg-current" aria-hidden="true" />
                            )}
                            {STATUS_LABEL[doc.status] ?? doc.status}
                          </span>
                        </td>

                        <td className="whitespace-nowrap px-3 py-3">
                          {doc.risk ? (
                            <RiskBadge band={doc.risk.band} score={doc.risk.score} size="sm" hasWarning={false} />
                          ) : (
                            <span className="text-xs text-[var(--text-muted)]">{inProgress ? "Analysing…" : "—"}</span>
                          )}
                        </td>

                        <td className="whitespace-nowrap px-3 py-3">
                          {counts ? (
                            <ul className="flex items-center gap-2.5 font-mono text-xs tabular-nums text-[var(--text-secondary)]">
                              {SEVERITY_COUNTS.map((sev) => (
                                <li key={sev.key} className="inline-flex items-center gap-1" title={`${sev.label[0].toUpperCase()}${sev.label.slice(1)}`}>
                                  <span className={cn("size-2 rounded-full", sev.dot)} aria-hidden="true" />
                                  {counts[sev.key] || 0}
                                  <span className="sr-only"> {sev.label}</span>
                                </li>
                              ))}
                            </ul>
                          ) : (
                            <span className="text-xs text-[var(--text-muted)]">—</span>
                          )}
                        </td>

                        <td className="whitespace-nowrap px-4 py-3 text-right" onClick={(e) => e.stopPropagation()}>
                          <DropdownMenu.Root>
                            <DropdownMenu.Trigger asChild>
                              <button
                                type="button"
                                aria-label={`Options for ${doc.filename}`}
                                className="cursor-pointer rounded-xs p-1.5 text-[var(--text-muted)] transition-colors hover:bg-[var(--bg-card-muted)] hover:text-[var(--text-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                              >
                                <MoreVertical className="size-4" aria-hidden="true" />
                              </button>
                            </DropdownMenu.Trigger>
                            <DropdownMenu.Portal>
                              <DropdownMenu.Content
                                align="end"
                                sideOffset={4}
                                className="z-40 min-w-[160px] rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] p-1 text-xs shadow-[0_8px_24px_rgba(12,10,9,0.12)]"
                              >
                                <DropdownMenu.Item
                                  onSelect={() => router.push(`/app/documents/${doc.id}`)}
                                  className={cn(MENU_ITEM, "text-[var(--text-primary)]")}
                                >
                                  <ExternalLink className="size-3.5" aria-hidden="true" />
                                  Open report
                                </DropdownMenu.Item>
                                <DropdownMenu.Separator className="my-1 h-px bg-[var(--border-subtle)]" />
                                <DropdownMenu.Item
                                  onSelect={() => setDeleteDoc(doc)}
                                  className={cn(MENU_ITEM, "text-red-700 data-[highlighted]:bg-red-50 dark:text-red-400 dark:data-[highlighted]:bg-red-950/40")}
                                >
                                  <Trash2 className="size-3.5" aria-hidden="true" />
                                  Delete
                                </DropdownMenu.Item>
                              </DropdownMenu.Content>
                            </DropdownMenu.Portal>
                          </DropdownMenu.Root>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </section>

      <DeleteDialog
        open={Boolean(deleteDoc)}
        onOpenChange={(open) => !open && setDeleteDoc(null)}
        onConfirm={confirmDelete}
        documentTitle={deleteDoc?.filename}
        isDeleting={isDeleting}
      />
    </div>
  );
}
