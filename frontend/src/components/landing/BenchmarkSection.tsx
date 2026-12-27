"use client";

import React, { useState, useRef, useEffect } from "react";
import { CornerDots, ExternalLinkIcon } from "./Icons";
import { ScrollHighlight } from "./ScrollHighlight";

interface BenchmarkTab {
  id: string;
  tag: string;
  stat: string;
  subtitle: string;
}

const TABS: BenchmarkTab[] = [
  {
    id: "forensics",
    tag: "PDF FORENSICS",
    stat: "100.0%",
    subtitle: "PRECISION ON SYNTHETIC TEST FILES",
  },
  {
    id: "consistency",
    tag: "CONSISTENCY",
    stat: "100.0%",
    subtitle: "OF SYNTHETIC AMOUNT & DATE CHANGES FOUND",
  },
  {
    id: "generalization",
    tag: "UNSEEN CUAD",
    stat: "83.0%",
    subtitle: "OF 100 REAL CONTRACTS SCORED LOW",
  },
];

const VIEWS = ["EVALUATION RECALL", "PRECISION", "FALSE ALARMS", "CUAD GENERALIZATION"];

const BARS = [
  {
    rank: "01",
    name: "Amount Mismatch",
    stat: "100.0%",
    height: "100%",
    bgColor: "bg-stone-900",
    textColor: "text-stone-50",
    isLeader: true,
  },
  {
    rank: "02",
    name: "Date Shift",
    stat: "100.0%",
    height: "100%",
    bgColor: "bg-[#44403b]",
    textColor: "text-stone-50",
    isLeader: false,
  },
  {
    rank: "03",
    name: "PDF Forensics",
    stat: "100.0%",
    height: "100%",
    bgColor: "bg-stone-800",
    textColor: "text-stone-50",
    isLeader: false,
  },
  {
    rank: "04",
    name: "Party Swap",
    stat: "85.1%",
    height: "85.1%",
    bgColor: "bg-stone-400",
    textColor: "text-stone-900",
    isLeader: false,
  },
  {
    rank: "05",
    name: "Real Contracts Scored Low",
    stat: "83.0%",
    height: "83.0%",
    bgColor: "bg-stone-300",
    textColor: "text-stone-900",
    isLeader: false,
  },
];

export function BenchmarkSection() {
  const [activeTab, setActiveTab] = useState<string>("forensics");
  const [activeView, setActiveView] = useState<string>("EVALUATION RECALL");
  const chartContainerRef = useRef<HTMLDivElement>(null);

  const [reducedMotion] = useState(() => {
    if (typeof window !== "undefined") {
      return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    }
    return false;
  });
  const [isVisible, setIsVisible] = useState(reducedMotion);

  useEffect(() => {
    if (reducedMotion) return;

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) {
          setIsVisible(true);
          observer.disconnect();
        }
      },
      { threshold: 0.1 }
    );

    if (chartContainerRef.current) {
      observer.observe(chartContainerRef.current);
    }

    return () => observer.disconnect();
  }, [reducedMotion]);

  return (
    <section
      aria-label="Benchmarks"
      className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]"
    >
      {/* Side gutter left */}
      <div className="hidden h-full bg-stone-50 md:block" />

      {/* Main Content Container */}
      <div className="flex w-full flex-col gap-px bg-stone-200">
        {/* Top 3 Benchmark Metric Tabs */}
        <div
          role="tablist"
          className="relative grid grid-cols-1 gap-2 bg-stone-50 p-2 sm:grid-cols-3"
        >
          <CornerDots />
          {/* Subtle Grid Pattern inside tabs bar */}
          <div className="absolute inset-0 bg-grid-stone pointer-events-none" />

          {TABS.map((tab) => {
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                role="tab"
                type="button"
                aria-selected={isActive}
                onClick={() => setActiveTab(tab.id)}
                className={`group relative z-10 flex min-h-[120px] cursor-pointer flex-col items-start justify-between rounded-xs border p-5 text-left transition-all hover:-translate-y-0.5 active:translate-y-0 ${
                  isActive
                    ? "border-stone-900 bg-stone-900 text-stone-50 shadow-sm"
                    : "border-stone-300 bg-stone-50 text-stone-900 shadow-2xs hover:border-stone-500 hover:bg-white"
                }`}
              >
                <span
                  className={`font-mono text-[10px] uppercase tracking-[0.12em] ${
                    isActive ? "text-stone-400" : "text-stone-500"
                  }`}
                >
                  {tab.tag}
                </span>

                <span className="font-sans text-[28px] sm:text-[32px] font-normal leading-tight">
                  {tab.stat}
                </span>

                <span
                  className={`font-mono text-[10px] uppercase tracking-[0.08em] ${
                    isActive ? "text-stone-300" : "text-stone-500"
                  }`}
                >
                  {tab.subtitle}
                </span>
              </button>
            );
          })}
        </div>

        {/* 2-Column Benchmark Content Grid */}
        <div className="grid w-full grid-cols-1 gap-px bg-stone-200 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:min-h-[480px]">
          {/* Left Column: Heading, Filter, and Link */}
          <div className="relative flex h-full flex-col justify-between gap-6 bg-stone-50 p-6 md:p-8 lg:p-10 overflow-hidden">
            <CornerDots />
            <div className="absolute inset-0 bg-grid-stone pointer-events-none" />

            <div className="relative z-10 flex flex-col gap-5">
              <span className="font-mono text-[10px] uppercase tracking-[0.12em] text-stone-500 font-medium">
                Benchmark
              </span>

              {/* Headline */}
              <h2 className="max-w-md font-sans text-[26px] sm:text-[30px] lg:text-[34px] font-normal leading-[1.1] tracking-[-0.02em] text-stone-900">
                Rigorous evaluation on{" "}
                <ScrollHighlight bgClassName="bg-[#dbeafe]" borderClassName="border border-blue-200/60">
                  legal contracts
                </ScrollHighlight>
                .
              </h2>

              {/* Subtitle */}
              <p className="max-w-md font-sans text-[14.5px] leading-relaxed text-stone-600 font-light">
                Tested on synthetic contracts we altered ourselves and on 100 unseen real contracts
                from the public CUAD set. Weak results are listed too.
              </p>

              {/* VIEW Filter - shifted upwards directly below description */}
              <div className="flex flex-col gap-2 pt-2">
                <span className="font-mono text-[9px] uppercase tracking-[0.12em] text-stone-500 font-medium">
                  View
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {VIEWS.map((view) => {
                    const isSelected = activeView === view;
                    return (
                      <button
                        key={view}
                        type="button"
                        onClick={() => setActiveView(view)}
                        className={`rounded-xs px-3 py-1.5 font-mono text-[10px] uppercase tracking-[0.08em] transition-colors cursor-pointer ${
                          isSelected
                            ? "bg-stone-900 text-stone-50"
                            : "bg-stone-100 text-stone-500 hover:bg-stone-200 hover:text-stone-900"
                        }`}
                      >
                        {view}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Read Benchmark Link */}
            <div className="relative z-10 pt-2">
              <a
                href="https://github.com/ashmitrana24/Aeqi-v1/blob/main/docs/evaluation.md"
                target="_blank"
                rel="noopener noreferrer"
                className="group inline-flex items-center gap-1.5 font-mono text-[12px] uppercase tracking-[0.08em] text-stone-900 hover:text-stone-600 transition-colors"
              >
                Read the benchmark
                <ExternalLinkIcon className="size-2.5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
              </a>
            </div>
          </div>

          {/* Right Column: Comparative Accuracy Bar Chart */}
          <div className="relative flex h-full flex-col justify-between bg-stone-50 p-6 md:p-8 lg:p-10 overflow-hidden">
            <CornerDots />

            {/* Chart Area */}
            <div ref={chartContainerRef} className="relative flex flex-col justify-between">
              {/* Background horizontal guideline marks */}
              <div
                aria-hidden="true"
                className="absolute inset-0 flex flex-col justify-between pointer-events-none pb-12"
              >
                <div className="border-t border-stone-200/70" />
                <div className="border-t border-stone-200/70" />
                <div className="border-t border-stone-200/70" />
                <div className="border-t border-stone-300" />
              </div>

              {/* The 5 Vertical Comparison Bars */}
              <div
                className="relative grid h-[260px] sm:h-[280px] items-end gap-2.5 sm:gap-4 z-10 pb-2"
                style={{ gridTemplateColumns: "repeat(5, minmax(0, 1fr))" }}
              >
                {BARS.map((bar, idx) => (
                  <div
                    key={bar.name}
                    className="group flex h-full min-w-0 items-end justify-center cursor-pointer"
                  >
                    <div
                      aria-label={`${bar.name}: ${bar.stat}`}
                      className={`benchmark-bar relative flex w-full max-w-[92px] flex-col items-center justify-between rounded-t-xs border border-b-0 will-change-transform origin-bottom transition-transform duration-200 group-hover:-translate-y-2 group-hover:shadow-md ${
                        bar.isLeader
                          ? "border-stone-900 shadow-sm"
                          : "border-stone-300 group-hover:border-stone-500"
                      } ${bar.bgColor}`}
                      style={{
                        height: bar.height,
                        transformOrigin: "bottom center",
                        transform: isVisible || reducedMotion ? "scaleY(1)" : "scaleY(0)",
                        transition: reducedMotion
                          ? "none"
                          : `transform 0.85s cubic-bezier(0.16, 1, 0.3, 1) ${idx * 0.08}s`,
                      }}
                    >
                      {/* Logo Icon on top of the bar */}
                      <div className="flex shrink-0 items-center justify-center pt-2.5 transition-transform duration-200 group-hover:scale-110">
                        {bar.isLeader ? (
                          <div className="size-4 text-stone-50">
                            <svg viewBox="0 0 24 24" fill="currentColor">
                              <polygon points="12,2 22,8.5 12,15 2,8.5" />
                              <polygon points="12,10 22,16.5 12,23 2,16.5" opacity="0.6" />
                            </svg>
                          </div>
                        ) : (
                          <div className="size-3.5 text-stone-400">
                            <svg viewBox="0 0 24 24" fill="currentColor">
                              <polygon points="12,2 22,8.5 12,15 2,8.5" />
                            </svg>
                          </div>
                        )}
                      </div>

                      {/* Stat Percentage inside the bar */}
                      <span
                        className={`benchmark-stat font-mono text-[11px] font-medium tabular-nums pb-2 ${bar.textColor}`}
                        style={{
                          opacity: isVisible || reducedMotion ? 1 : 0,
                          transition: reducedMotion
                            ? "none"
                            : `opacity 0.4s ease-out ${idx * 0.08 + 0.2}s`,
                        }}
                      >
                        {bar.stat}
                      </span>
                    </div>
                  </div>
                ))}
              </div>

              {/* Bottom Labels below the chart */}
              <div
                className="mt-3.5 grid gap-2 z-10 border-t border-stone-200 pt-2.5"
                style={{ gridTemplateColumns: "repeat(5, minmax(0, 1fr))" }}
              >
                {BARS.map((bar) => (
                  <div
                    key={bar.name}
                    className="flex min-h-[46px] min-w-0 flex-col items-center gap-1 text-center"
                  >
                    <span className="font-mono text-[10px] text-stone-400 tabular-nums">
                      {bar.rank}
                    </span>
                    <span
                      className={`max-w-[88px] text-[11px] leading-tight font-medium ${
                        bar.isLeader ? "text-stone-900" : "text-stone-600"
                      }`}
                    >
                      {bar.name}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Bottom Methodology Box */}
            <div className="mt-4 rounded-xs bg-stone-100 p-3.5 sm:p-4 border border-stone-200/60 z-10">
              <div className="font-mono text-[9px] uppercase tracking-[0.12em] text-stone-500 font-medium">
                {activeView}
              </div>
              <p className="mt-1 max-w-2xl text-[12.5px] text-stone-700 leading-relaxed font-light">
                {activeView === "PRECISION"
                  ? "100.0% precision on synthetic files with later edits and hidden text. On 11 real contracts altered with outside tools, 94 of 99 changes were found. The checks were improved using those same 11 contracts."
                  : activeView === "FALSE ALARMS"
                  ? "None of 120 clean synthetic contracts was flagged. On clean contracts built from real CUAD text, 9% to 13% were flagged for review."
                  : activeView === "CUAD GENERALIZATION"
                  ? "83 of 100 unseen real CUAD contracts scored low, 17 scored medium and none scored high. Some of the 17 contain real drafting errors."
                  : "On synthetic contracts: 33 of 33 changed amounts, 34 of 34 shifted dates and 40 of 47 swapped parties were found. Deleted clauses are a weak spot: only 15 of 52 were found."}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Side gutter right */}
      <div className="hidden h-full bg-stone-50 md:block" />
    </section>
  );
}
