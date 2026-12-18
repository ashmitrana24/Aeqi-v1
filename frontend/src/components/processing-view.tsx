"use client";

import React from "react";
import Link from "next/link";
import { CheckCircle2, AlertTriangle, XCircle, ArrowLeft, Loader2, RotateCw } from "lucide-react";
import type { JobStatusResponse, JobStageItem } from "@/lib/api";
import { Frame, Kicker, tactileButtonClasses } from "@/components/ui";
import { cn } from "@/lib/utils";

interface ProcessingViewProps {
  job: JobStatusResponse | null | undefined;
  filename?: string;
  onRefresh?: () => void;
}

const STAGE_STATE: Record<string, { label: string; tone: string }> = {
  done: { label: "Done", tone: "text-emerald-700 dark:text-emerald-400" },
  running: { label: "Running", tone: "text-[var(--accent)]" },
  error: { label: "Failed", tone: "text-red-700 dark:text-red-400" },
  skipped: { label: "Skipped", tone: "text-amber-700 dark:text-amber-400" },
};
const PENDING = { label: "Waiting", tone: "text-[var(--text-muted)]" };

export function friendlyJobError(errorMsg?: string | null): string {
  if (!errorMsg) return "Analysis could not be completed for this document.";
  const lower = errorMsg.toLowerCase();
  if (lower.includes("password") || lower.includes("encrypt")) {
    return "This PDF is password-protected or encrypted. Unlock the file, then upload it again.";
  }
  if (lower.includes("corrupt") || lower.includes("damaged") || lower.includes("eof marker")) {
    return "The PDF structure is damaged or unreadable. Re-export the file and upload it again.";
  }
  if (lower.includes("not a pdf") || lower.includes("magic byte")) {
    return "The uploaded file is not a valid PDF document.";
  }
  if (lower.includes("page limit") || lower.includes("max pages")) {
    return "The document has more pages than the upload limit allows.";
  }
  return errorMsg;
}

function StageIcon({ status }: { status: string }) {
  const cls = "size-4";
  if (status === "done") return <CheckCircle2 className={cn(cls, "text-emerald-600 dark:text-emerald-400")} aria-hidden="true" />;
  if (status === "running") return <Loader2 className={cn(cls, "animate-spin text-[var(--accent)]")} aria-hidden="true" />;
  if (status === "error") return <XCircle className={cn(cls, "text-red-600 dark:text-red-400")} aria-hidden="true" />;
  if (status === "skipped") return <AlertTriangle className={cn(cls, "text-amber-600 dark:text-amber-400")} aria-hidden="true" />;
  return <span className="size-1.5 rounded-full bg-[var(--border-hover)]" aria-hidden="true" />;
}

export function ProcessingView({ job, filename }: ProcessingViewProps) {
  const isDead = job?.status === "dead";
  const isRetrying = job?.status === "retry_wait";
  const stages = job?.stages || [];
  const doneCount = stages.filter((s) => s.status === "done" || s.status === "skipped").length;
  const current = stages.find((s) => s.status === "running");

  const announcement = isDead
    ? "Analysis failed."
    : isRetrying
      ? "Analysis hit a problem and will retry automatically."
      : current
        ? `${current.label}: step ${stages.indexOf(current) + 1} of ${stages.length}.`
        : "Waiting to start.";

  return (
    <div className="mx-auto flex min-h-[60vh] w-full max-w-xl flex-col justify-center px-4 py-10 sm:py-14">
      <Frame
        kicker="Analysis pipeline"
        actions={
          stages.length > 0 ? (
            <span className="font-mono text-[11px] tabular-nums text-[var(--text-muted)]">
              {doneCount}/{stages.length}
            </span>
          ) : null
        }
      >
        <div className="mb-6">
          <h1 className="truncate text-lg font-semibold text-[var(--text-primary)]" title={filename}>
            {filename || "Analysing contract"}
          </h1>
          <p className="mt-1 text-sm text-[var(--text-secondary)]">
            {isDead
              ? "Analysis stopped because of a problem with this document."
              : "Checking the file for tampering, the text for contradictions, and extracting key terms."}
          </p>
        </div>

        <p className="sr-only" role="status" aria-live="polite">
          {announcement}
        </p>

        {isDead && (
          <div
            role="alert"
            className="mb-6 rounded-xs border border-red-200 bg-red-50 p-4 text-sm text-red-800 dark:border-red-800/60 dark:bg-red-950/40 dark:text-red-300"
          >
            <div className="flex items-start gap-2.5">
              <XCircle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
              <div>
                <p className="font-semibold">Analysis failed</p>
                <p className="mt-1 leading-relaxed">{friendlyJobError(job?.last_error)}</p>
              </div>
            </div>
          </div>
        )}

        {isRetrying && (
          <div className="mb-6 flex items-start gap-2.5 rounded-xs border border-amber-200 bg-amber-50 p-3.5 text-sm text-amber-900 dark:border-amber-800/60 dark:bg-amber-950/40 dark:text-amber-200">
            <RotateCw className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <p>
              Attempt {job?.attempts ?? 1} of {job?.max_attempts ?? "?"} hit a problem. Aeqi will retry
              automatically; you can leave this page.
            </p>
          </div>
        )}

        {stages.length > 0 && (
          <div
            className="mb-5 h-1 w-full overflow-hidden rounded-full bg-[var(--bg-card-muted)]"
            role="progressbar"
            aria-label="Analysis progress"
            aria-valuemin={0}
            aria-valuemax={stages.length}
            aria-valuenow={doneCount}
          >
            <div
              className={cn("h-full transition-[width] duration-500", isDead ? "bg-red-600" : "bg-[var(--accent)]")}
              style={{ width: `${(doneCount / stages.length) * 100}%` }}
            />
          </div>
        )}

        <ol className="divide-y divide-[var(--border-subtle)] border-y border-[var(--border-subtle)]">
          {stages.map((stage: JobStageItem, index: number) => {
            const state = STAGE_STATE[stage.status] ?? PENDING;
            const active = stage.status === "running";
            return (
              <li
                key={stage.key}
                aria-current={active ? "step" : undefined}
                className={cn("flex items-center gap-3 py-3", active && "bg-[var(--accent-subtle)]/50 -mx-6 px-6")}
              >
                <span className="w-6 font-mono text-[11px] tabular-nums text-[var(--text-muted)]">
                  {String(index + 1).padStart(2, "0")}
                </span>
                <span className="flex size-5 items-center justify-center">
                  <StageIcon status={stage.status} />
                </span>
                <span
                  className={cn(
                    "flex-1 text-sm",
                    stage.status === "done" || active ? "text-[var(--text-primary)]" : "text-[var(--text-secondary)]",
                    active && "font-medium",
                  )}
                >
                  {stage.label}
                </span>
                <span className={cn("font-mono text-[10.5px] uppercase tracking-[1.2px]", state.tone)}>{state.label}</span>
              </li>
            );
          })}
        </ol>

        <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
          <Link
            href="/app"
            className="inline-flex items-center gap-1.5 rounded-xs text-sm text-[var(--text-secondary)] transition-colors hover:text-[var(--text-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
          >
            <ArrowLeft className="size-3.5" aria-hidden="true" />
            Back to documents
          </Link>
          {isDead && (
            <Link href="/app" className={tactileButtonClasses("primary", "sm")}>
              Upload another contract
            </Link>
          )}
        </div>
      </Frame>
      {!isDead && (
        <Kicker className="mt-4 text-center">You can leave this page. Analysis continues in the background.</Kicker>
      )}
    </div>
  );
}
