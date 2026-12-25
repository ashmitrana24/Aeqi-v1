"use client";

import React, { useState, useEffect, useRef } from "react";
import { Document, Page, pdfjs } from "react-pdf";
import "react-pdf/dist/Page/AnnotationLayer.css";
import "react-pdf/dist/Page/TextLayer.css";
import { ZoomIn, ZoomOut, Maximize2, Loader2, AlertCircle } from "lucide-react";
import type { FindingHighlightItem } from "@/lib/api";
import { computeHighlightStyle } from "@/lib/pdf-coordinates";

// Configure pdf.js worker locally from /pdf.worker.min.mjs (Zero external CDN calls)
if (typeof window !== "undefined") {
  pdfjs.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.mjs";
}

interface HighlightWithFindingId {
  highlight: FindingHighlightItem;
  findingId: string;
  /** Finding title, used as the highlight's accessible name. */
  label?: string;
}

interface PdfViewerProps {
  fileUrl: string;
  highlights: HighlightWithFindingId[];
  selectedFindingId: string | null;
  onSelectFinding: (findingId: string) => void;
  targetPage?: number | null;
}

export function PdfViewer({
  fileUrl,
  highlights,
  selectedFindingId,
  onSelectFinding,
  targetPage,
}: PdfViewerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const pageRefs = useRef<Map<number, HTMLDivElement>>(new Map());

  const [numPages, setNumPages] = useState<number | null>(null);
  const [containerWidth, setContainerWidth] = useState<number>(600);
  const [scale, setScale] = useState<number>(1.0);
  const [pdfLoadError, setPdfLoadError] = useState<string | null>(null);

  // Resize observer to auto-fit container width
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const updateWidth = () => {
      const w = el.clientWidth;
      if (w > 100) {
        setContainerWidth(w - 32); // padding offset
      }
    };

    updateWidth();
    const observer = new ResizeObserver(updateWidth);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  // Scroll to target page when card is clicked
  useEffect(() => {
    if (!targetPage || targetPage < 1) return;
    const container = containerRef.current;
    const pageEl = pageRefs.current.get(targetPage);
    if (!container || !pageEl) return;
    // Scroll only the PDF pane. scrollIntoView would also scroll the window.
    const top =
      pageEl.getBoundingClientRect().top - container.getBoundingClientRect().top + container.scrollTop - 16;
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    container.scrollTo({ top, behavior: reduceMotion ? "auto" : "smooth" });
  }, [targetPage]);

  const onDocumentLoadSuccess = ({ numPages }: { numPages: number }) => {
    setNumPages(numPages);
    setPdfLoadError(null);
  };

  const onDocumentLoadError = (err: Error) => {
    setPdfLoadError(err.message || "Failed to render PDF document.");
  };

  const handleZoomIn = () => setScale((s) => Math.min(2.5, s + 0.15));
  const handleZoomOut = () => setScale((s) => Math.max(0.6, s - 0.15));
  const handleFitWidth = () => setScale(1.0);

  const baseRenderWidth = Math.max(300, containerWidth * scale);

  return (
    <div className="flex h-full flex-col bg-[var(--bg-card-muted)]">
      {/* Viewer toolbar */}
      <div className="flex h-11 items-center justify-between border-b border-[var(--border-subtle)] bg-[var(--bg-card)] px-4">
        <p className="font-mono text-[11px] uppercase tracking-[0.84px] text-[var(--text-muted)]">
          {numPages ? `${numPages} ${numPages === 1 ? "page" : "pages"}` : "Loading…"}
          <span className="mx-2" aria-hidden="true">·</span>
          <span className="tabular-nums" aria-live="polite">{Math.round(scale * 100)}%</span>
        </p>

        <div className="flex items-center gap-1" role="group" aria-label="Zoom">
          {([
            ["Zoom out", handleZoomOut, ZoomOut],
            ["Zoom in", handleZoomIn, ZoomIn],
            ["Fit to width", handleFitWidth, Maximize2],
          ] as const).map(([label, onClick, Icon]) => (
            <button
              key={label}
              type="button"
              onClick={onClick}
              aria-label={label}
              title={label}
              className="flex size-7 cursor-pointer items-center justify-center rounded-xs text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-card-muted)] hover:text-[var(--text-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
            >
              <Icon className="size-4" aria-hidden="true" />
            </button>
          ))}
        </div>
      </div>

      {/* PDF Pages Container with Continuous Scroll */}
      <div
        ref={containerRef}
        className="flex-1 overflow-y-auto p-4 flex flex-col items-center gap-6 focus-visible:outline focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[var(--accent)]"
        id="pdf-scroll-container"
        tabIndex={0}
        role="region"
        aria-label="Contract pages"
      >
        {pdfLoadError && (
          <div
            role="alert"
            className="my-auto flex max-w-md items-center gap-3 rounded-xs border border-red-200 bg-red-50 p-4 text-xs text-red-800 dark:border-red-800/60 dark:bg-red-950/40 dark:text-red-300"
          >
            <AlertCircle className="size-5 shrink-0" aria-hidden="true" />
            <div>
              <p className="font-semibold text-sm">Cannot display PDF</p>
              <p className="mt-1">{pdfLoadError}</p>
            </div>
          </div>
        )}

        <Document
          file={fileUrl}
          onLoadSuccess={onDocumentLoadSuccess}
          onLoadError={onDocumentLoadError}
          loading={
            <div className="my-12 flex flex-col items-center gap-2 text-[var(--text-muted)]">
              <Loader2 className="size-5 animate-spin text-[var(--accent)]" aria-hidden="true" />
              <span className="font-mono text-[11px] uppercase tracking-wider">Rendering pages…</span>
            </div>
          }
        >
          {numPages &&
            Array.from(new Array(numPages), (_, index) => {
              const pageNumber = index + 1;
              // A highlight without a page has no place to go; don't guess page 1.
              const pageHighlights = highlights.filter((h) => h.highlight.page === pageNumber);

              return (
                <div
                  key={`page_${pageNumber}`}
                  ref={(el) => {
                    if (el) pageRefs.current.set(pageNumber, el);
                    else pageRefs.current.delete(pageNumber);
                  }}
                  className="relative bg-white shadow-[0_1px_3px_rgba(12,10,9,0.08),0_8px_24px_rgba(12,10,9,0.06)] ring-1 ring-stone-950/10 dark:ring-white/10"
                  style={{ width: baseRenderWidth }}
                  data-page-number={pageNumber}
                >
                  <Page
                    pageNumber={pageNumber}
                    width={baseRenderWidth}
                    renderAnnotationLayer={false}
                    renderTextLayer={true}
                    loading={
                      <div
                        className="flex items-center justify-center bg-stone-50"
                        style={{ height: baseRenderWidth * 1.3 }}
                      >
                        <Loader2 className="size-5 animate-spin text-stone-400" aria-hidden="true" />
                      </div>
                    }
                  />

                  {/* Highlight Overlays Layer */}
                  <div className="absolute inset-0 pointer-events-none overflow-hidden">
                    {pageHighlights.map((item, hIdx) => {
                      const { highlight, findingId, label } = item;
                      const isSelected = findingId === selectedFindingId;
                      const style = computeHighlightStyle({
                        bbox: highlight.bbox || [0, 0, 0, 0],
                        pageWidth: highlight.page_width || 595,
                        pageHeight: highlight.page_height || 842,
                        rotation: highlight.rotation || 0,
                        renderedWidth: baseRenderWidth,
                      });

                      return (
                        <div
                          key={`hl_${pageNumber}_${findingId}_${hIdx}`}
                          onClick={(e) => {
                            e.stopPropagation();
                            onSelectFinding(findingId);
                          }}
                          onKeyDown={(e) => {
                            if (e.key === "Enter" || e.key === " ") {
                              e.preventDefault();
                              onSelectFinding(findingId);
                            }
                          }}
                          tabIndex={0}
                          role="button"
                          aria-pressed={isSelected}
                          aria-label={`${label ? `Highlight: ${label}` : "Finding highlight"}, page ${pageNumber}${highlight.approximate ? " (approximate location)" : ""}`}
                          className={`pointer-events-auto absolute cursor-pointer rounded-xs transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-blue-03 ${
                            highlight.approximate
                              ? "border-2 border-dashed border-amber-500 bg-amber-400/20 hover:bg-amber-400/35"
                              : "border border-amber-500/80 bg-amber-300/30 hover:bg-amber-300/50"
                          } ${
                            isSelected
                              ? "highlight-selected z-20 border-blue-03 bg-blue-03/25 ring-2 ring-blue-03/80"
                              : "z-10"
                          }`}
                          style={{
                            left: `${style.left}px`,
                            top: `${style.top}px`,
                            width: `${style.width}px`,
                            height: `${style.height}px`,
                          }}
                          data-testid="finding-highlight"
                          data-finding-id={findingId}
                          data-page={pageNumber}
                        />
                      );
                    })}
                  </div>

                  {/* Page Number Label in Footer */}
                  <div className="absolute -bottom-5 right-0 font-mono text-[10px] tabular-nums text-[var(--text-muted)]">
                    {pageNumber} / {numPages}
                  </div>
                </div>
              );
            })}
        </Document>
      </div>
    </div>
  );
}
