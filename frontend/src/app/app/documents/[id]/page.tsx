"use client";

import React, { useState, useMemo, use } from "react";
import nextDynamic from "next/dynamic";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  Trash2,
  AlertCircle,
  Loader2,
  Sparkles,
  FileDown,
  GitCompare,
} from "lucide-react";
import * as Tabs from "@radix-ui/react-tabs";

import {
  api,
  type FindingResponse,
  type FindingHighlightItem,
} from "@/lib/api";
import { cn, formatBytes, formatDate } from "@/lib/utils";
import { tactileButtonClasses } from "@/components/ui";
import { ProcessingView } from "@/components/processing-view";
import { SummaryCard } from "@/components/summary-card";
import { FindingsTab } from "@/components/findings-tab";
import { ClauseRiskTab } from "@/components/clause-risk-tab";
import { ClausesTab } from "@/components/clauses-tab";
import { KeyTermsTab } from "@/components/key-terms-tab";
import { AskTab } from "@/components/ask-tab";
import { useLlmStatus } from "@/lib/hooks/use-ask";
import { DeleteDialog } from "@/components/delete-dialog";
import { ComparePickerDialog } from "@/components/compare-picker-dialog";
import { useToast } from "@/components/toast-context";

export const dynamic = "force-dynamic";

const TAB_TRIGGER =
  "flex shrink-0 cursor-pointer items-center gap-1.5 border-b-2 px-2.5 py-3 font-mono text-[11px] uppercase tracking-[0.84px] transition-colors " +
  "border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)] " +
  "data-[state=active]:border-[var(--accent)] data-[state=active]:text-[var(--text-primary)] " +
  "focus-visible:outline focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[var(--accent)]";

const TAB_COUNT =
  "rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card-muted)] px-1.5 font-mono text-[10px] tabular-nums";

const SPLIT_MIN = 30;
const SPLIT_MAX = 75;

// Dynamic import for PDF viewer with ssr: false
const DynamicPdfViewer = nextDynamic(
  () => import("@/components/pdf-viewer").then((mod) => mod.PdfViewer),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-full min-h-[400px] w-full flex-col items-center justify-center gap-2 bg-[var(--bg-card-muted)] text-xs text-[var(--text-muted)]">
        <Loader2 className="size-5 animate-spin text-[var(--accent)]" aria-hidden="true" />
        <span className="font-mono uppercase tracking-wider">Loading PDF viewer…</span>
      </div>
    ),
  }
);

interface DocumentPageProps {
  params: Promise<{ id: string }>;
}

export default function DocumentReportPage({ params }: DocumentPageProps) {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { showToast } = useToast();

  const resolvedParams = use(params);
  const docId = resolvedParams.id;

  // Selected finding state for bi-directional highlight synchronization
  const [selectedFindingId, setSelectedFindingId] = useState<string | null>(null);
  const [targetPage, setTargetPage] = useState<number | null>(null);

  // Active right-panel tab
  const [activeTab, setActiveTab] = useState<"findings" | "clause-risk" | "clauses" | "key-terms" | "ask">("findings");
  const [externalPrompt, setExternalPrompt] = useState<{
    question: string;
    focus_clause_ids?: string[];
  } | null>(null);

  // Mobile / tablet viewport tabs: "pdf" vs "panel"
  const [mobileTab, setMobileTab] = useState<"pdf" | "panel">("pdf");

  // Resizable split divider state (percentage for left pane on desktop)
  const [splitRatio, setSplitRatio] = useState<number>(55);
  const [isResizing, setIsResizing] = useState<boolean>(false);

  // Delete dialog state
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [showCompareDialog, setShowCompareDialog] = useState(false);

  // 1. Query Document details
  const {
    data: doc,
    isLoading: isDocLoading,
    isError: isDocError,
    error: docError,
  } = useQuery({
    queryKey: ["document", docId],
    queryFn: () => api.getDocument(docId),
    retry: 1,
  });

  // 2. Query Job details (polled if job not yet succeeded/dead)
  const jobId = doc?.latest_job_id;

  const { data: job } = useQuery({
    queryKey: ["job", jobId],
    queryFn: () => (jobId ? api.getJob(jobId) : null),
    enabled: Boolean(jobId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "succeeded" || status === "dead" ? false : 1500;
    },
  });

  const isJobDead = job?.status === "dead" || doc?.latest_job_status === "dead";
  const isJobSucceeded =
    !isJobDead && (job?.status === "succeeded" || doc?.latest_job_status === "succeeded");

  React.useEffect(() => {
    if (job?.status === "succeeded" && doc?.latest_job_status !== "succeeded") {
      queryClient.invalidateQueries({ queryKey: ["document", docId] });
    }
  }, [job?.status, doc?.latest_job_status, queryClient, docId]);

  // 3. Query Risk Summary
  const { data: riskSummary } = useQuery({
    queryKey: ["document-risk", docId],
    queryFn: () => api.getDocumentRisk(docId),
    enabled: isJobSucceeded,
  });

  const { data: clauseRisk, isError: isClauseRiskError } = useQuery({
    queryKey: ["document-clause-risk", docId],
    queryFn: () => api.getDocumentClauseRisk(docId),
    enabled: isJobSucceeded,
  });

  // 4. Query Findings with highlights & feedback
  const { data: findingsData } = useQuery({
    queryKey: ["document-findings", docId],
    queryFn: () => api.getDocumentFindings(docId),
    enabled: isJobSucceeded,
  });

  // 5. Query Clauses
  const { data: clausesData } = useQuery({
    queryKey: ["document-clauses", docId],
    queryFn: () => api.getDocumentClauses(docId),
    enabled: isJobSucceeded,
  });

  // 6. Query Attributes (Key Terms)
  const { data: attributesData } = useQuery({
    queryKey: ["document-attributes", docId],
    queryFn: () => api.getDocumentAttributes(docId),
    enabled: isJobSucceeded,
  });

  // User profile & LLM service status for Ask gating
  const { data: currentUser } = useQuery({
    queryKey: ["user-me"],
    queryFn: () => api.getMe(),
  });
  const { data: llmStatus } = useLlmStatus();
  const isUserVerified = currentUser?.email_verified ?? true;
  const isAskAvailable = llmStatus?.available ?? true;

  // Feedback mutation with optimistic updates
  const feedbackMutation = useMutation({
    mutationFn: async ({
      findingId,
      verdict,
    }: {
      findingId: string;
      verdict: "confirmed" | "dismissed" | null;
    }) => {
      if (verdict === null) {
        return api.deleteFindingFeedback(findingId);
      }
      return api.setFindingFeedback(findingId, verdict);
    },
    onMutate: async ({ findingId, verdict }) => {
      await queryClient.cancelQueries({ queryKey: ["document-findings", docId] });
      const prevData = queryClient.getQueryData<{ items: FindingResponse[]; total: number }>([
        "document-findings",
        docId,
      ]);

      if (prevData) {
        queryClient.setQueryData(["document-findings", docId], {
          ...prevData,
          items: prevData.items.map((f) =>
            f.id === findingId
              ? {
                  ...f,
                  feedback: verdict ? { verdict, note: null, created_at: new Date().toISOString() } : null,
                }
              : f
          ),
        });
      }

      return { prevData };
    },
    onError: (_err, _vars, context) => {
      if (context?.prevData) {
        queryClient.setQueryData(["document-findings", docId], context.prevData);
      }
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["document-findings", docId] });
    },
  });

  const handleFeedbackChange = (findingId: string, verdict: "confirmed" | "dismissed" | null) => {
    const finding = findingsData?.items.find((f) => f.id === findingId);
    const findingTitle = finding?.title || "Issue";
    const oldVerdict = (finding?.feedback?.verdict as "confirmed" | "dismissed" | undefined) || null;

    feedbackMutation.mutate({ findingId, verdict });

    if (verdict) {
      showToast(
        `${verdict === "confirmed" ? "Confirmed" : "Dismissed"}: ${findingTitle}`,
        () => {
          // Undo handler restores oldVerdict
          feedbackMutation.mutate({ findingId, verdict: oldVerdict });
        }
      );
    } else {
      showToast(`Reset review status for: ${findingTitle}`);
    }
  };

  const handleSelectFinding = (findingId: string, page?: number | null) => {
    setSelectedFindingId(findingId);
    if (page && page > 0) {
      setTargetPage(page);
    }
    // On small screens, switch to PDF tab when finding is selected
    if (window.innerWidth < 1024) {
      setMobileTab("pdf");
    }
  };

  const handleSelectPage = (page: number) => {
    setTargetPage(page);
    if (window.innerWidth < 1024) {
      setMobileTab("pdf");
    }
  };

  const handleDelete = async () => {
    setIsDeleting(true);
    try {
      await api.deleteDocument(docId);
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      router.push("/app");
    } catch {
      setIsDeleting(false);
    }
  };

  // Compile all highlights across findings for the PDF viewer
  const highlightsList = useMemo(() => {
    const list: { highlight: FindingHighlightItem; findingId: string; label?: string }[] = [];
    (findingsData?.items || []).forEach((f) => {
      (f.highlights || []).forEach((h) => {
        list.push({ highlight: h, findingId: f.id, label: f.title || f.type });
      });
    });
    return list;
  }, [findingsData]);

  // Handle divider drag resizing
  const handleMouseDownResize = (e: React.MouseEvent) => {
    e.preventDefault();
    setIsResizing(true);

    const onMouseMove = (moveEvent: MouseEvent) => {
      const container = document.getElementById("split-workbench-container");
      if (!container) return;
      const rect = container.getBoundingClientRect();
      const currentX = moveEvent.clientX - rect.left;
      const pct = Math.max(SPLIT_MIN, Math.min(SPLIT_MAX, (currentX / rect.width) * 100));
      setSplitRatio(pct);
    };

    const onMouseUp = () => {
      setIsResizing(false);
      window.removeEventListener("mousemove", onMouseMove);
      window.removeEventListener("mouseup", onMouseUp);
    };

    window.addEventListener("mousemove", onMouseMove);
    window.addEventListener("mouseup", onMouseUp);
  };

  const handleResizeKey = (e: React.KeyboardEvent) => {
    const step = e.shiftKey ? 10 : 2;
    if (e.key === "ArrowLeft") setSplitRatio((r) => Math.max(SPLIT_MIN, r - step));
    else if (e.key === "ArrowRight") setSplitRatio((r) => Math.min(SPLIT_MAX, r + step));
    else if (e.key === "Home") setSplitRatio(SPLIT_MIN);
    else if (e.key === "End") setSplitRatio(SPLIT_MAX);
    else return;
    e.preventDefault();
  };

  // Loading Document Skeleton
  if (isDocLoading) {
    return (
      <div className="mx-auto flex min-h-[60vh] w-full max-w-5xl flex-col items-center justify-center p-8">
        <Loader2 className="mb-3 size-6 animate-spin text-[var(--accent)]" aria-hidden="true" />
        <p className="font-mono text-[11px] uppercase tracking-[1.4px] text-[var(--text-muted)]" role="status">
          Loading contract report…
        </p>
      </div>
    );
  }

  // Not Found / Error State
  if (isDocError || !doc) {
    return (
      <div className="mx-auto flex min-h-[60vh] max-w-md flex-col items-center justify-center px-4 text-center">
        <AlertCircle className="mb-3 size-8 text-red-600 dark:text-red-400" aria-hidden="true" />
        <h1 className="text-lg font-semibold text-[var(--text-primary)]">Contract not found</h1>
        <p className="mt-1 max-w-sm text-sm text-[var(--text-secondary)]">
          {docError instanceof Error
            ? docError.message
            : "The document you are looking for does not exist or may have been deleted."}
        </p>
        <div className="mt-6">
          <Link href="/app" className={tactileButtonClasses("primary", "sm")}>
            <ArrowLeft className="size-3.5" aria-hidden="true" />
            Back to documents
          </Link>
        </div>
      </div>
    );
  }

  // If job is still queued/running or failed (dead), show the processing stepper
  if (!isJobSucceeded || isJobDead) {
    return <ProcessingView job={job} filename={doc.original_filename} />;
  }

  const findings = findingsData?.items || [];
  const clauses = clausesData?.items || [];
  const attributes = attributesData;

  return (
    <div className="flex flex-1 flex-col">
      {/* Sticky document toolbar, pinned under the 56px app header */}
      <div className="sticky top-14 z-20 border-b border-[var(--border-subtle)] bg-[var(--bg-app)]/90 backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-7xl items-center justify-between gap-3 px-4 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <Link
              href="/app"
              aria-label="Back to document list"
              className="flex size-8 shrink-0 items-center justify-center rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] text-[var(--text-secondary)] transition-colors hover:border-[var(--border-hover)] hover:text-[var(--text-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
            >
              <ArrowLeft className="size-4" aria-hidden="true" />
            </Link>
            <div className="min-w-0">
              <h1 className="truncate text-sm font-semibold text-[var(--text-primary)]" title={doc.original_filename}>
                {doc.original_filename}
              </h1>
              <p className="truncate font-mono text-[11px] tabular-nums text-[var(--text-muted)]">
                {formatDate(doc.created_at)} · {formatBytes(doc.size_bytes)}
                {doc.page_count ? ` · ${doc.page_count} pp` : ""}
              </p>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            <a
              href={api.getReportUrl(docId)}
              download
              aria-label="Download report as PDF"
              className={tactileButtonClasses("secondary", "sm")}
            >
              <FileDown className="size-3.5" aria-hidden="true" />
              <span className="hidden md:inline">Download report</span>
            </a>
            <button
              type="button"
              onClick={() => setShowCompareDialog(true)}
              aria-label="Compare with another version"
              className={tactileButtonClasses("secondary", "sm")}
            >
              <GitCompare className="size-3.5" aria-hidden="true" />
              <span className="hidden md:inline">Compare versions</span>
              <span className="md:hidden">Compare</span>
            </button>
            <button
              type="button"
              onClick={() => setShowDeleteDialog(true)}
              aria-label="Delete document"
              className={cn(
                tactileButtonClasses("secondary", "sm"),
                "text-red-700 hover:text-red-800 dark:text-red-400 dark:hover:text-red-300",
              )}
            >
              <Trash2 className="size-3.5" aria-hidden="true" />
              <span className="hidden md:inline">Delete</span>
            </button>
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1">
        <div className="mx-auto max-w-7xl space-y-5 p-4 sm:p-6">
          {/* Summary Card */}
          <SummaryCard
            summary={riskSummary}
            onSelectFinding={handleSelectFinding}
            findings={findingsData?.items}
          />

          {/* Below 1024px the PDF and the analysis panel share one slot */}
          <div
            role="group"
            aria-label="Show"
            className="grid grid-cols-2 gap-px overflow-hidden rounded-xs border border-[var(--border-subtle)] bg-[var(--border-subtle)] lg:hidden"
          >
            {([
              ["pdf", "PDF"],
              ["panel", "Analysis"],
            ] as const).map(([key, label]) => (
              <button
                key={key}
                type="button"
                aria-pressed={mobileTab === key}
                onClick={() => setMobileTab(key)}
                className={cn(
                  "cursor-pointer py-2.5 font-mono text-[11px] uppercase tracking-[0.84px] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[var(--accent)]",
                  mobileTab === key
                    ? "bg-[var(--bg-card)] text-[var(--text-primary)]"
                    : "bg-[var(--bg-card-muted)] text-[var(--text-muted)] hover:text-[var(--text-primary)]",
                )}
              >
                {label}
              </button>
            ))}
          </div>

          {/* Split View Container (Desktop 55/45 Resizable) */}
          <div
            id="split-workbench-container"
            style={
              {
                "--split-left": `${splitRatio}%`,
                "--split-right": `${100 - splitRatio}%`,
              } as React.CSSProperties
            }
            className={`relative flex h-[calc(100dvh-10rem)] min-h-[560px] w-full overflow-hidden rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] lg:h-[780px] ${
              isResizing ? "select-none cursor-col-resize" : ""
            }`}
          >
            {/* Left Pane: PDF Viewer */}
            <div
              id="pdf-viewer-pane"
              className={`h-full overflow-hidden w-full lg:w-[var(--split-left)] ${
                mobileTab === "panel" ? "hidden lg:block" : "block"
              }`}
            >
              <DynamicPdfViewer
                fileUrl={api.getPdfFileUrl(docId)}
                highlights={highlightsList}
                selectedFindingId={selectedFindingId}
                onSelectFinding={(fid) => handleSelectFinding(fid)}
                targetPage={targetPage}
              />
            </div>

            {/* Resizable divider (desktop): drag, or focus and use the arrow keys */}
            <div
              role="separator"
              aria-orientation="vertical"
              aria-label="Resize PDF and analysis panels"
              aria-controls="pdf-viewer-pane"
              aria-valuemin={SPLIT_MIN}
              aria-valuemax={SPLIT_MAX}
              aria-valuenow={Math.round(splitRatio)}
              tabIndex={0}
              onMouseDown={handleMouseDownResize}
              onKeyDown={handleResizeKey}
              className="group z-20 hidden w-2 cursor-col-resize select-none items-center justify-center border-x border-[var(--border-subtle)] bg-[var(--bg-card-muted)] transition-colors hover:bg-[var(--accent-subtle)] focus-visible:bg-[var(--accent-subtle)] focus-visible:outline-none lg:flex"
            >
              <div className="h-8 w-0.5 bg-[var(--border-hover)] transition-colors group-hover:bg-[var(--accent)] group-focus-visible:bg-[var(--accent)]" />
            </div>

            {/* Right Pane: Tabs (Findings | Clauses | Key terms) */}
            <div
              className={`h-full overflow-hidden flex flex-col w-full lg:w-[var(--split-right)] ${
                mobileTab === "pdf" ? "hidden lg:flex" : "flex"
              }`}
            >
              <Tabs.Root
                value={activeTab}
                onValueChange={(val) => setActiveTab(val as typeof activeTab)}
                className="flex h-full flex-col"
              >
                {/* Tab Navigation Header */}
                <Tabs.List
                  aria-label="Report sections"
                  className="flex overflow-x-auto border-b border-[var(--border-subtle)] bg-[var(--bg-card)] px-2"
                >
                  <Tabs.Trigger value="findings" className={TAB_TRIGGER}>
                    Findings
                    <span className={TAB_COUNT}>{findings.length}</span>
                  </Tabs.Trigger>
                  <Tabs.Trigger value="clause-risk" className={TAB_TRIGGER}>
                    Clause risk
                    {clauseRisk && <span className={TAB_COUNT}>{clauseRisk.items?.length ?? 0}</span>}
                  </Tabs.Trigger>
                  <Tabs.Trigger value="clauses" className={TAB_TRIGGER}>
                    Clauses
                    <span className={TAB_COUNT}>{clauses.length}</span>
                  </Tabs.Trigger>
                  <Tabs.Trigger value="key-terms" className={TAB_TRIGGER}>
                    Key terms
                  </Tabs.Trigger>
                  <Tabs.Trigger value="ask" className={TAB_TRIGGER}>
                    Ask Aeqi
                  </Tabs.Trigger>
                </Tabs.List>

                {/* Tab 1: Findings Content */}
                <Tabs.Content value="findings" className="flex-1 overflow-hidden focus:outline-none">
                  <FindingsTab
                    findings={findings}
                    selectedFindingId={selectedFindingId}
                    onSelectFinding={handleSelectFinding}
                    onFeedbackChange={handleFeedbackChange}
                    onAskAboutFinding={(finding) => {
                      const clauseIds: string[] = [];
                      if (finding.clause_ref) clauseIds.push(finding.clause_ref);
                      const details = finding.details as Record<string, unknown> | undefined;
                      if (details && Array.isArray(details.clause_ids)) {
                        for (const cid of details.clause_ids) {
                          if (typeof cid === "string" && !clauseIds.includes(cid)) clauseIds.push(cid);
                        }
                      }
                      setExternalPrompt({
                        question: "Explain this in plain English.",
                        focus_clause_ids: clauseIds,
                      });
                      setActiveTab("ask");
                      if (mobileTab === "pdf") setMobileTab("panel");
                    }}
                    isAskAvailable={isAskAvailable}
                    isUserVerified={isUserVerified}
                  />
                </Tabs.Content>

                {/* Clause risk: contract terms, kept apart from the integrity findings */}
                <Tabs.Content value="clause-risk" className="flex-1 overflow-hidden focus:outline-none">
                  <ClauseRiskTab summary={clauseRisk} isError={isClauseRiskError} onSelectPage={handleSelectPage} />
                </Tabs.Content>

                {/* Tab 2: Clauses Content */}
                <Tabs.Content value="clauses" className="flex-1 overflow-hidden focus:outline-none">
                  <ClausesTab
                    clauses={clauses}
                    onSelectPage={handleSelectPage}
                    onAskAboutClause={(clause) => {
                      setExternalPrompt({
                        question: "Explain this in plain English.",
                        focus_clause_ids: clause.clause_id ? [clause.clause_id] : [],
                      });
                      setActiveTab("ask");
                      if (mobileTab === "pdf") setMobileTab("panel");
                    }}
                    isAskAvailable={isAskAvailable}
                    isUserVerified={isUserVerified}
                  />
                </Tabs.Content>

                {/* Tab 3: Key Terms Content */}
                <Tabs.Content value="key-terms" className="flex-1 overflow-hidden focus:outline-none">
                  <KeyTermsTab
                    attributes={attributes}
                    clauses={clauses}
                    onSelectPage={handleSelectPage}
                  />
                </Tabs.Content>

                {/* Tab 4: Ask Aeqi Content */}
                <Tabs.Content value="ask" id="ask-tab-panel" className="flex-1 overflow-hidden focus:outline-none">
                  <AskTab
                    documentId={docId}
                    onSelectCitation={(citation) => {
                      handleSelectPage(citation.page);
                      const matchingFinding = findings.find(
                        (f) =>
                          f.page === citation.page ||
                          (f.clause_ref && f.clause_ref.includes(citation.clause_id))
                      );
                      if (matchingFinding) {
                        setSelectedFindingId(matchingFinding.id);
                      }
                      setMobileTab("pdf");
                    }}
                    externalPrompt={externalPrompt}
                    onClearExternalPrompt={() => setExternalPrompt(null)}
                  />
                </Tabs.Content>
              </Tabs.Root>
            </div>
          </div>
        </div>
      </div>

      {/* Mobile Floating Return Button to Ask Tab */}
      {mobileTab === "pdf" && activeTab === "ask" && (
        <button
          type="button"
          onClick={() => setMobileTab("panel")}
          aria-label="Back to Ask Aeqi"
          className={cn(tactileButtonClasses("primary", "md"), "fixed bottom-4 right-4 z-40 shadow-lg lg:hidden")}
        >
          <Sparkles className="size-4" aria-hidden="true" />
          Back to Ask Aeqi
        </button>
      )}

      {/* Delete Dialog */}
      <DeleteDialog
        open={showDeleteDialog}
        onOpenChange={setShowDeleteDialog}
        onConfirm={handleDelete}
        documentTitle={doc.original_filename}
        isDeleting={isDeleting}
      />

      {/* Compare Picker Dialog */}
      <ComparePickerDialog
        open={showCompareDialog}
        onOpenChange={setShowCompareDialog}
        currentDocId={docId}
        currentDocName={doc?.original_filename}
      />
    </div>
  );
}
