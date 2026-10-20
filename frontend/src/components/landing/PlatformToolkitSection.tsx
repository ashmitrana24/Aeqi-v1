"use client";

import React from "react";
import {
  CornerDots,
  ShieldCheckIcon,
  FastForwardIcon,
  SparklesIcon,
  WorkflowIcon,
  AnalyticsIcon,
} from "./Icons";
import {
  ConfidenceScoringIsometric,
  MultiSpeedModesIsometric,
} from "./ToolkitIsometricDrawings";
import { ComposerTraceScan } from "./ComposerTraceScan";
import { ContractWorkflowScan } from "./ContractWorkflowScan";
import { AccuracyChartScan } from "./AccuracyChartScan";
import { ScrollHighlight } from "./ScrollHighlight";

export function PlatformToolkitSection() {
  return (
    <section className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]">
      {/* Side gutter left */}
      <div className="relative hidden h-full bg-stone-100 md:block">
        {/* Rotated section marker in the left gutter column */}
        <p className="absolute top-16 right-4 -rotate-90 font-mono text-[11px] uppercase tracking-widest text-stone-400 select-none">
          ( <span className="text-stone-600 font-medium">02</span> / 04 )
        </p>
      </div>

      {/* Main Content Container */}
      <div className="flex w-full flex-col gap-px bg-stone-200">
        {/* Section Header Card (Screenshot 3) */}
        <div className="relative flex w-full flex-col items-center justify-center gap-6 bg-stone-100 px-6 py-12 text-center md:px-12 md:py-16 lg:py-20">
          <CornerDots />

          {/* Headline matching exact word count (7 words) with purple pill */}
          <h2 className="max-w-3xl font-sans text-[26px] sm:text-[34px] lg:text-[42px] font-normal leading-[1.18] tracking-[-0.025em] text-stone-800">
            <ScrollHighlight bgClassName="bg-[#dbd8f6]" borderClassName="border border-purple-200/70">
              Production-ready
            </ScrollHighlight>{" "}
            contract verification takes more than models.
          </h2>

          {/* Subtitle matching exact word count (10 words) */}
          <p className="max-w-xl text-[16px] md:text-[18px] text-stone-600 font-light leading-relaxed">
            A batteries-included toolkit to go from contracts to production, fast.
          </p>
        </div>

        {/* Row 1: 2-Column Grid (Confidence Scoring & Fast Mode) */}
        <div className="grid grid-cols-1 gap-px bg-stone-200 md:grid-cols-2 md:grid-rows-[auto_1fr]">
          {/* Card 1: Confidence Scoring */}
          <div className="flex flex-col gap-px bg-stone-200 md:col-span-1 md:row-span-2 md:grid md:grid-rows-subgrid">
            {/* Text description header */}
            <div className="relative flex flex-col justify-between gap-4 bg-stone-100 p-8 lg:p-10">
              <CornerDots />
              <div className="flex flex-col gap-4">
                <div className="flex items-center gap-3">
                  <div className="flex size-7 items-center justify-center rounded-xs border border-stone-300 bg-stone-100 text-stone-700 shadow-2xs">
                    <ShieldCheckIcon className="size-4" />
                  </div>
                  <h3 className="font-sans text-[18px] md:text-[20px] font-medium text-stone-800 tracking-[-0.01em]">
                    Confidence scoring
                  </h3>
                </div>
                <p className="text-[14px] md:text-[15px] leading-relaxed text-stone-500 font-light">
                  <span className="font-medium text-stone-800">
                    Flag uncertainty before closing.
                  </span>{" "}
                  Enable a multi-pass forensic agent that checks every clause to flag
                  potential tampering, so you catch disputes before your partners sign.
                </p>
              </div>
            </div>

            {/* Diagram area (fig.06) with Confidence Scoring Isometric */}
            <div className="relative flex h-full min-h-[300px] flex-1 flex-col justify-stretch bg-stone-100 p-3">
              <ConfidenceScoringIsometric />
            </div>
          </div>

          {/* Card 2: Fast Mode */}
          <div className="flex flex-col gap-px bg-stone-200 md:col-span-1 md:row-span-2 md:grid md:grid-rows-subgrid">
            {/* Text description header */}
            <div className="relative flex flex-col justify-between gap-4 bg-stone-100 p-8 lg:p-10">
              <CornerDots />
              <div className="flex flex-col gap-4">
                <div className="flex items-center gap-3">
                  <div className="flex size-7 items-center justify-center rounded-xs border border-stone-300 bg-stone-100 text-stone-700 shadow-2xs">
                    <FastForwardIcon className="size-4" />
                  </div>
                  <h3 className="font-sans text-[18px] md:text-[20px] font-medium text-stone-800 tracking-[-0.01em]">
                    Fast mode
                  </h3>
                </div>
                <p className="text-[14px] md:text-[15px] leading-relaxed text-stone-500 font-light">
                  <span className="font-medium text-stone-800">
                    Toggle between multiple audit modes.
                  </span>{" "}
                  Low latency for real-time signing flows, cost optimized for bulk
                  repos, or maximum forensic rigor when litigation matters.
                </p>
              </div>
            </div>

            {/* Diagram area (fig.07) with Multi-Speed Modes Isometric */}
            <div className="relative flex h-full min-h-[300px] flex-1 flex-col justify-stretch bg-stone-100 p-3">
              <MultiSpeedModesIsometric />
            </div>
          </div>
        </div>

        {/* Row 2: Full-Width Composer Agent Card */}
        <div className="relative flex flex-col lg:flex-row items-stretch justify-between bg-stone-100 overflow-hidden">
          <CornerDots />
          <div className="absolute inset-0 bg-grid-stone opacity-50 pointer-events-none" />

          {/* Left Text Box */}
          <div className="relative z-10 flex max-w-lg lg:w-[440px] xl:w-[480px] shrink-0 flex-col justify-center gap-4 p-8 md:p-12 lg:p-16">
            <div className="flex items-center gap-3">
              <div className="flex size-7 items-center justify-center rounded-xs border border-stone-300 bg-stone-100 text-stone-700 shadow-2xs">
                <SparklesIcon className="size-4" />
              </div>
              <h3 className="font-sans text-[20px] md:text-[24px] font-medium text-stone-800 tracking-[-0.01em]">
                Aeqi Assistant
              </h3>
            </div>
            <p className="text-[14px] md:text-[16px] leading-relaxed text-stone-600 font-light">
              <span className="font-medium text-stone-900">
                Grounded contract analysis and conversational audit.
              </span>{" "}
              Ask questions about obligations, liabilities, and anomalies with verified clause
              citations. Available in the review workbench once signed in. Explicit consent is
              required before any contract excerpt is sent to external LLM providers.
            </p>
            <div className="flex items-center gap-2 mt-1 font-mono text-[11px] uppercase tracking-wider text-amber-800 bg-amber-50 border border-amber-200 px-2.5 py-1 rounded-xs w-fit">
              <span>● Available once signed in</span>
            </div>
          </div>

          {/* Right Trace Animation */}
          <div className="relative z-10 flex-1 flex items-center justify-center lg:justify-end overflow-hidden self-stretch min-h-[460px] lg:min-h-[480px]">
            {/* Rotated fig.08 label */}
            <div className="absolute top-1/2 right-2 -translate-y-1/2 rotate-90 z-20 pointer-events-none">
            </div>
            <ComposerTraceScan className="w-full h-full" />
          </div>
        </div>

        {/* Row 3: 2-Column Grid (Workflows & Studio Evals, Screenshot 2) */}
        <div className="grid grid-cols-1 gap-px bg-stone-200 md:grid-cols-2 md:grid-rows-[auto_1fr]">
          {/* Card 4: Document workflows */}
          <div className="flex flex-col gap-px bg-stone-200 md:col-span-1 md:row-span-2 md:grid md:grid-rows-subgrid">
            <div className="relative flex flex-col justify-between gap-4 bg-stone-100 p-8 lg:p-10">
              <CornerDots />
              <div className="flex flex-col gap-4">
                <div className="flex items-center gap-3">
                  <div className="flex size-7 items-center justify-center rounded-xs border border-stone-300 bg-stone-100 text-stone-700 shadow-2xs">
                    <WorkflowIcon className="size-4" />
                  </div>
                  <h3 className="font-sans text-[18px] md:text-[20px] font-medium text-stone-800 tracking-[-0.01em]">
                    Contract workflows
                  </h3>
                </div>
                <p className="text-[14px] md:text-[15px] leading-relaxed text-stone-500 font-light">
                  <span className="font-medium text-stone-800">
                    End-to-end orchestration for legal verification.
                  </span>{" "}
                  Build multi-step workflows that scan, diff, verify, audit, and
                  quarantine with versioning and auditability out of the box.
                </p>
              </div>
            </div>

            {/* Workflow Tree Animation (fig.09) */}
            <div className="relative flex h-full min-h-[300px] flex-1 flex-col justify-center items-center bg-stone-100 overflow-hidden">
              <div className="absolute inset-0 bg-grid-stone opacity-60 pointer-events-none" />
              {/* Rotated fig.09 label */}
              <div className="absolute top-1/2 left-1.5 -translate-y-1/2 -rotate-90 z-20 pointer-events-none">
              </div>

              <ContractWorkflowScan className="relative z-10 w-full h-full" />
            </div>
          </div>

          {/* Card 5: Studio & Evals */}
          <div className="flex flex-col gap-px bg-stone-200 md:col-span-1 md:row-span-2 md:grid md:grid-rows-subgrid">
            <div className="relative flex flex-col justify-between gap-4 bg-stone-100 p-8 lg:p-10">
              <CornerDots />
              <div className="flex flex-col gap-4">
                <div className="flex items-center gap-3">
                  <div className="flex size-7 items-center justify-center rounded-xs border border-stone-300 bg-stone-100 text-stone-700 shadow-2xs">
                    <AnalyticsIcon className="size-4" />
                  </div>
                  <h3 className="font-sans text-[18px] md:text-[20px] font-medium text-stone-800 tracking-[-0.01em]">
                    Studio &amp; evals
                  </h3>
                </div>
                <p className="text-[14px] md:text-[15px] leading-relaxed text-stone-500 font-light">
                  <span className="font-medium text-stone-800">
                    Ditch the manual spreadsheets and empower legal counsel.
                  </span>{" "}
                  Iterate on rules, run evals, catch revisions, and sign with
                  confidence, all from one intuitive interface.
                </p>
              </div>
            </div>

            {/* Evaluation Chart Mockup (fig.010) */}
            <div className="relative flex h-full min-h-[300px] flex-1 flex-col justify-center items-center bg-stone-100 p-6 overflow-hidden">
              <div className="absolute inset-0 bg-grid-stone opacity-60 pointer-events-none" />

              {/* Rotated fig.010 label */}
              <div className="absolute top-1/2 right-1.5 -translate-y-1/2 rotate-90 z-20 pointer-events-none">
              </div>

              <div className="relative z-10 w-full flex items-center justify-center">
                <AccuracyChartScan className="w-full max-w-[415px] mx-auto" />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Side gutter right */}
      <div className="hidden h-full bg-stone-100 md:block" />
    </section>
  );
}
