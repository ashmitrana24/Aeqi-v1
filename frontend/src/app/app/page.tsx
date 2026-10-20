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
  Info,
} from "lucide-react";
import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import { api, type DocumentListItem } from "@/lib/api";
import { formatBytes, formatDate } from "@/lib/utils";
import { RiskBadge } from "@/components/risk-badge";
import { DeleteDialog } from "@/components/delete-dialog";

const MAX_FILE_SIZE = 25 * 1024 * 1024; // 25 MB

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
      const hasPending = items.some((it) => it.status === "queued" || it.status === "running");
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

  return (
    <div className="mx-auto w-full max-w-5xl px-4 py-8 sm:px-6 sm:py-12">
      {/* Unverified Email Alert Banner */}
      {isUnverified && (
        <div
          role="alert"
          aria-live="polite"
          className="mb-8 rounded-lg border border-amber-300 bg-amber-50 p-4 text-xs sm:text-sm text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200"
        >
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-start gap-2.5">
              <Mail className="size-4.5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold text-amber-950 dark:text-amber-100">
                  Verify your email address
                </p>
                <p className="mt-0.5 text-amber-800 dark:text-amber-300">
                  Document upload and analysis are disabled until you verify your email address (
                  <strong className="font-medium">{currentUser?.email}</strong>).
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleResendVerification}
              disabled={isResending}
              className="inline-flex shrink-0 items-center justify-center rounded-md border border-amber-400 bg-white px-3 py-1.5 text-xs font-medium text-amber-950 shadow-xs hover:bg-amber-100/60 dark:border-amber-800 dark:bg-amber-900/60 dark:text-amber-100 dark:hover:bg-amber-900 disabled:opacity-50 cursor-pointer"
            >
              {isResending ? "Sending..." : "Resend verification link"}
            </button>
          </div>
          {resendStatus && (
            <p className="mt-2 text-xs font-mono text-amber-900 dark:text-amber-200 pl-7">
              {resendStatus}
            </p>
          )}
        </div>
      )}

      {/* Duplicate Upload Notification Banner */}
      {duplicateInfo && (
        <div
          role="status"
          aria-live="polite"
          className="mb-8 flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-lg border border-blue-300 bg-blue-50 p-4 text-xs sm:text-sm text-blue-950 dark:border-blue-900/60 dark:bg-blue-950/40 dark:text-blue-200"
        >
          <div className="flex items-center gap-2.5">
            <CheckCircle2 className="size-5 text-blue-600 dark:text-blue-400 shrink-0" />
            <span>
              <strong>{duplicateInfo.message}.</strong> We identified this identical contract in your account.
            </span>
          </div>
          <Link
            href={`/app/documents/${duplicateInfo.documentId}`}
            className="inline-flex shrink-0 items-center gap-1.5 font-medium text-blue-700 underline hover:text-blue-900 dark:text-blue-300 dark:hover:text-blue-100"
          >
            <span>View existing document</span>
            <ExternalLink className="size-3.5" />
          </Link>
        </div>
      )}

      {/* Page Title & Mission */}
      <div className="mb-8 text-center sm:mb-10">
        <h1 className="text-2xl font-semibold tracking-tight text-[var(--text-primary)] sm:text-3xl">
          Review contracts for tampering, contradictions and key terms
        </h1>
        <p className="mt-2 text-sm text-[var(--text-secondary)] sm:text-base max-w-2xl mx-auto">
          An evidence-based workbench that flags structural tampering, internal contradictions,
          and ambiguous definitions in contracts.
        </p>
      </div>

      {/* Main Upload Dropzone */}
      <div className="mb-10">
        <div
          onDrop={handleDrop}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onClick={() => {
            if (!isUploading && !isUnverified) {
              fileInputRef.current?.click();
            }
          }}
          className={`relative flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 sm:p-12 text-center transition-all ${
            isUnverified
              ? "border-[var(--border-subtle)] bg-[var(--bg-card-muted)]/50 opacity-70 cursor-not-allowed"
              : dragActive
              ? "border-[var(--accent)] bg-[var(--accent-subtle)] scale-[1.01]"
              : "border-[var(--border-subtle)] bg-[var(--bg-card)] hover:border-[var(--border-hover)] hover:bg-[var(--bg-card-muted)] cursor-pointer"
          }`}
          role="region"
          aria-label="File upload dropzone"
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,application/pdf"
            onChange={(e) => {
              if (e.target.files && e.target.files[0]) {
                handleFile(e.target.files[0]);
              }
            }}
            disabled={Boolean(isUnverified || isUploading)}
            className="hidden"
            aria-label="Upload PDF Contract"
          />

          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-[var(--accent-subtle)] text-[var(--accent)] mb-4">
            <UploadCloud className="h-6 w-6" />
          </div>

          <h2 className="text-base font-medium text-[var(--text-primary)]">
            {isUploading ? uploadProgress : "Upload a contract PDF"}
          </h2>
          <p className="mt-1 text-xs text-[var(--text-muted)] sm:text-sm">
            {isUnverified
              ? "Upload disabled: verify your email to analyze contracts"
              : "Drag & drop your PDF here, or click to browse (up to 25 MB)"}
          </p>

          {isUploading && (
            <div className="mt-4 flex items-center gap-2 text-xs font-mono text-[var(--accent)] animate-pulse">
              <RefreshCw className="h-3.5 w-3.5 animate-spin" />
              <span>{uploadProgress || "Uploading contract..."}</span>
            </div>
          )}
        </div>

        {/* Duplicate Upload Notice Banner */}
        {duplicateInfo && (
          <div
            role="status"
            className="mt-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 rounded-lg border border-blue-200 bg-blue-50 p-4 text-xs sm:text-sm text-blue-900 dark:border-blue-900/50 dark:bg-blue-950/40 dark:text-blue-200"
          >
            <div className="flex items-center gap-2.5">
              <Info className="h-4 w-4 shrink-0 text-blue-600 dark:text-blue-400" />
              <span>{duplicateInfo.message || "You already uploaded this file"}</span>
            </div>
            <Link
              href={`/app/documents/${duplicateInfo.documentId}`}
              className="inline-flex items-center gap-1 font-medium text-blue-700 underline hover:text-blue-900 dark:text-blue-300 dark:hover:text-blue-100 shrink-0"
            >
              View existing document &rarr;
            </Link>
          </div>
        )}

        {/* Upload Error Banner */}
        {uploadError && (
          <div
            role="alert"
            className="mt-3 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700 dark:border-red-900/50 dark:bg-red-950/40 dark:text-red-300"
          >
            <AlertCircle className="h-4 w-4 shrink-0 text-red-600" />
            <span>{uploadError}</span>
          </div>
        )}
      </div>

      {/* Pre-Loaded Sample Contracts Strip */}
      <div className="mb-12">
        <div className="flex items-center gap-2 mb-3">
          <FolderOpen className="h-4 w-4 text-[var(--text-muted)]" />
          <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
            Or try an instant sample agreement
          </h2>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          {SAMPLES.map((sample) => (
            <button
              key={sample.id}
              onClick={() => loadSample(sample.filename)}
              disabled={Boolean(isUploading || isUnverified)}
              className="flex flex-col text-left rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-card)] p-3.5 hover:border-[var(--accent)] hover:shadow-xs transition-all disabled:opacity-60 disabled:pointer-events-none cursor-pointer focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
            >
              <div className="flex items-center justify-between w-full">
                <span className="text-xs font-medium text-[var(--text-primary)]">
                  {sample.name}
                </span>
                <FileText className="h-3.5 w-3.5 text-[var(--text-muted)]" />
              </div>
              <p className="mt-1 text-[11px] text-[var(--text-secondary)] line-clamp-2">
                {sample.description}
              </p>
            </button>
          ))}
        </div>
      </div>

      {/* Documents Table / Recent Activity */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-semibold text-[var(--text-primary)]">
            Uploaded Contracts
          </h2>
          <button
            onClick={() => refetchDocs()}
            aria-label="Refresh contract list"
            className="flex items-center gap-1.5 text-xs text-[var(--text-muted)] hover:text-[var(--text-primary)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)] rounded p-1"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Refresh</span>
          </button>
        </div>

        {isDocsLoading ? (
          <div className="flex min-h-[160px] items-center justify-center rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-card)] p-8">
            <RefreshCw className="h-5 w-5 animate-spin text-[var(--text-muted)]" />
          </div>
        ) : isDocsError ? (
          <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-center text-xs text-red-700 dark:border-red-900/50 dark:bg-red-950/40 dark:text-red-300">
            {docsError instanceof Error ? docsError.message : "Failed to load contracts."}
          </div>
        ) : items.length === 0 ? (
          <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-card)] p-8 text-center">
            <FileText className="mx-auto h-8 w-8 text-[var(--text-muted)] mb-2" />
            <h3 className="text-sm font-medium text-[var(--text-primary)]">No contracts yet</h3>
            <p className="text-xs text-[var(--text-muted)] mt-1">
              Upload your first PDF agreement above to run the integrity verification.
            </p>
          </div>
        ) : (
          <div className="overflow-hidden rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-card)] shadow-xs">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-[var(--border-subtle)] bg-[var(--bg-card-muted)] text-[11px] uppercase tracking-wider font-semibold text-[var(--text-muted)]">
                    <th scope="col" className="py-3 px-4">Document</th>
                    <th scope="col" className="py-3 px-3">Uploaded</th>
                    <th scope="col" className="py-3 px-3">Status</th>
                    <th scope="col" className="py-3 px-3">Risk Assessment</th>
                    <th scope="col" className="py-3 px-3">Issues by Severity</th>
                    <th scope="col" className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-subtle)] text-sm">
                  {items.map((doc) => {
                    const isProcessing = doc.status === "queued" || doc.status === "running";
                    return (
                      <tr
                        key={doc.id}
                        onClick={() => router.push(`/app/documents/${doc.id}`)}
                        className="group cursor-pointer hover:bg-[var(--bg-card-muted)] transition-colors"
                      >
                        <td className="py-3 px-4 font-medium text-[var(--text-primary)]">
                          <div className="flex items-center gap-2.5">
                            <FileText className="h-4 w-4 text-[var(--text-muted)] group-hover:text-[var(--accent)] shrink-0 transition-colors" />
                            <div className="truncate max-w-xs sm:max-w-md">
                              <span className="block truncate">{doc.filename}</span>
                              <span className="text-[11px] text-[var(--text-muted)] font-normal">
                                {formatBytes(doc.size)} • {doc.page_count ? `${doc.page_count} pages` : "Pages unknown"}
                              </span>
                            </div>
                          </div>
                        </td>

                        <td className="py-3 px-3 text-xs text-[var(--text-secondary)] whitespace-nowrap">
                          {formatDate(doc.uploaded_at)}
                        </td>

                        <td className="py-3 px-3 whitespace-nowrap">
                          <span
                            className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium ${
                              doc.status === "succeeded"
                                ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300"
                                : doc.status === "dead"
                                ? "bg-red-50 text-red-700 dark:bg-red-950/40 dark:text-red-300"
                                : "bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300 animate-pulse"
                            }`}
                          >
                            <span className="h-1.5 w-1.5 rounded-full bg-current" />
                            <span className="capitalize">{doc.status}</span>
                          </span>
                        </td>

                        <td className="py-3 px-3 whitespace-nowrap">
                          {doc.risk ? (
                            <RiskBadge
                              band={doc.risk.band}
                              score={doc.risk.score}
                              size="sm"
                              hasWarning={false}
                            />
                          ) : (
                            <span className="text-xs text-[var(--text-muted)]">
                              {isProcessing ? "Analyzing..." : "Pending"}
                            </span>
                          )}
                        </td>

                        <td className="py-3 px-3 whitespace-nowrap">
                          {doc.finding_counts_by_severity ? (
                            <div className="flex items-center gap-2 text-xs tabular-nums text-[var(--text-secondary)]">
                              <span title="Critical" className="inline-flex items-center gap-1">
                                <span className="h-2 w-2 rounded-full bg-red-600" />
                                {doc.finding_counts_by_severity.critical || 0}
                              </span>
                              <span title="High" className="inline-flex items-center gap-1">
                                <span className="h-2 w-2 rounded-full bg-orange-500" />
                                {doc.finding_counts_by_severity.high || 0}
                              </span>
                              <span title="Medium" className="inline-flex items-center gap-1">
                                <span className="h-2 w-2 rounded-full bg-amber-500" />
                                {doc.finding_counts_by_severity.medium || 0}
                              </span>
                              <span title="Low" className="inline-flex items-center gap-1">
                                <span className="h-2 w-2 rounded-full bg-slate-400" />
                                {doc.finding_counts_by_severity.low || 0}
                              </span>
                            </div>
                          ) : (
                            <span className="text-xs text-[var(--text-muted)]">—</span>
                          )}
                        </td>

                        <td className="py-3 px-4 text-right whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                          <DropdownMenu.Root>
                            <DropdownMenu.Trigger asChild>
                              <button
                                aria-label="Open document options"
                                className="rounded-lg p-1.5 text-[var(--text-muted)] hover:bg-[var(--border-subtle)] hover:text-[var(--text-primary)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                              >
                                <MoreVertical className="h-4 w-4" />
                              </button>
                            </DropdownMenu.Trigger>
                            <DropdownMenu.Portal>
                              <DropdownMenu.Content
                                align="end"
                                className="z-40 min-w-[140px] rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-card)] p-1 shadow-lg text-xs"
                              >
                                <DropdownMenu.Item
                                  onClick={() => router.push(`/app/documents/${doc.id}`)}
                                  className="flex cursor-pointer items-center gap-2 rounded-md px-2.5 py-1.5 text-[var(--text-primary)] hover:bg-[var(--bg-card-muted)] focus:outline-none"
                                >
                                  <ExternalLink className="h-3.5 w-3.5" />
                                  <span>Open report</span>
                                </DropdownMenu.Item>
                                <DropdownMenu.Separator className="my-1 h-px bg-[var(--border-subtle)]" />
                                <DropdownMenu.Item
                                  onClick={() => setDeleteDoc(doc)}
                                  className="flex cursor-pointer items-center gap-2 rounded-md px-2.5 py-1.5 text-red-600 hover:bg-red-50 dark:hover:bg-red-950/40 focus:outline-none"
                                >
                                  <Trash2 className="h-3.5 w-3.5" />
                                  <span>Delete</span>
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
      </div>

      {/* Delete Confirmation Modal */}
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
