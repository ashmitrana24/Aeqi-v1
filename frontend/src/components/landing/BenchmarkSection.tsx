"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  AArrowDown,
  ArrowLeftRight,
  Banknote,
  CalendarDays,
  Crop,
  Droplet,
  EyeOff,
  FileCheck2,
  FileOutput,
  FilePenLine,
  FileText,
  FileX,
  Ghost,
  Layers2,
  Library,
  type LucideIcon,
  Scroll,
  SunDim,
  Type,
  Unlink,
} from "lucide-react";
import {
  BENCHMARK_VIEWS,
  type BenchmarkResult,
  type BenchmarkView,
  STRONG_RESULT_PERCENT,
  formatPercent,
  percent,
} from "@/lib/constants/benchmarks";
import { CornerDots, ExternalLinkIcon } from "./Icons";
import { ScrollHighlight } from "./ScrollHighlight";

/** One icon per measured check, keyed by result id. */
const RESULT_ICONS: Record<string, LucideIcon> = {
  amount_figure_only: Banknote,
  date_shift: CalendarDays,
  xref_break: Unlink,
  incremental_edit: FilePenLine,
  hidden_text: EyeOff,
  party_swap: ArrowLeftRight,
  clause_delete: FileX,
  white_text: Type,
  near_white_text: SunDim,
  one_point_text: AArrowDown,
  off_page_text: FileOutput,
  covered_by_white_box: Layers2,
  zero_opacity_text: Droplet,
  incremental_visible_edit: FilePenLine,
  clipped_away_text: Crop,
  invisible_render_mode: Ghost,
  clean_synthetic: FileCheck2,
  clean_cuad: FileText,
  benign_original: Scroll,
  cuad_all: Library,
};

const AXIS_STEPS = [1, 0.75, 0.5, 0.25, 0];

function barTone(result: BenchmarkResult, view: BenchmarkView): string {
  if (view.lowerIsBetter) return "border-stone-700 bg-stone-700";
  return percent(result) >= STRONG_RESULT_PERCENT
    ? "border-stone-900 bg-stone-900"
    : "border-stone-400 bg-stone-400";
}

function IconTile({ id }: { id: string }) {
  const Icon = RESULT_ICONS[id] ?? FileText;
  return (
    <span className="flex size-7 shrink-0 items-center justify-center rounded-xs border border-stone-300 bg-stone-50 text-stone-700 shadow-2xs transition-colors group-hover:border-stone-500 group-hover:text-stone-900">
      <Icon aria-hidden="true" className="size-4" strokeWidth={1.5} />
    </span>
  );
}

function LegendItem({ tone, children }: { tone: string; children: React.ReactNode }) {
  return (
    <span className="inline-flex items-center gap-1.5">
      <span aria-hidden="true" className={`size-2 ${tone}`} />
      {children}
    </span>
  );
}

/** Mounted once per view, so the bars rise again each time a card is chosen. */
function BenchmarkChart({ view }: { view: BenchmarkView }) {
  const chartRef = useRef<HTMLDivElement>(null);
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) {
          setIsVisible(true);
          observer.disconnect();
        }
      },
      { threshold: 0.1 },
    );
    if (chartRef.current) observer.observe(chartRef.current);
    return () => observer.disconnect();
  }, []);

  const columns = { gridTemplateColumns: `repeat(${view.results.length}, minmax(0, 1fr))` };
  const barSize = (result: BenchmarkResult) => `${(percent(result) / view.axisMax) * 100}%`;
  const grow = (index: number) => `transform 0.85s cubic-bezier(0.16, 1, 0.3, 1) ${index * 0.06}s`;

  return (
    <div ref={chartRef} className="relative z-10 flex flex-1 flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
        <h3 className="font-mono text-[10px] font-medium uppercase tracking-[0.12em] text-stone-600">
          {view.chartTitle}
        </h3>
        <p className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-stone-500">
          {view.lowerIsBetter ? (
            <LegendItem tone="bg-stone-700">Shorter is better</LegendItem>
          ) : (
            <>
              <LegendItem tone="bg-stone-900">{STRONG_RESULT_PERCENT}% or more</LegendItem>
              <LegendItem tone="bg-stone-400">Below {STRONG_RESULT_PERCENT}%</LegendItem>
            </>
          )}
        </p>
      </div>

      {/* Upright bars, from the sm breakpoint up */}
      <div className="hidden flex-1 flex-col sm:flex">
        <div aria-hidden="true" className="relative mt-4 min-h-[260px] flex-1">
          {AXIS_STEPS.map((step) => (
            <div
              key={step}
              className={`absolute inset-x-0 border-t ${step === 0 ? "border-stone-400" : "border-stone-200"}`}
              style={{ bottom: `${step * 100}%` }}
            >
              <span className="absolute left-0 w-8 -translate-y-1/2 bg-stone-50 pr-1 text-right font-mono text-[10px] leading-none tabular-nums text-stone-500">
                {step * view.axisMax}%
              </span>
            </div>
          ))}

          <div className="absolute inset-y-0 left-10 right-0 grid gap-2 lg:gap-3" style={columns}>
            {view.results.map((result, index) => (
              <div key={result.id} className="group relative">
                <div
                  className={`absolute inset-x-0 bottom-0 mx-auto min-h-[2px] max-w-[72px] origin-bottom rounded-t-xs border border-b-0 motion-reduce:transition-none! ${barTone(result, view)}`}
                  style={{
                    height: barSize(result),
                    transform: isVisible ? "scaleY(1)" : "scaleY(0)",
                    transition: grow(index),
                  }}
                />
                <span
                  className="absolute inset-x-0 pb-1.5 text-center font-mono text-[11px] font-medium tabular-nums text-stone-900 motion-reduce:transition-none!"
                  style={{
                    bottom: barSize(result),
                    opacity: isVisible ? 1 : 0,
                    transition: `opacity 0.4s ease-out ${index * 0.06 + 0.3}s`,
                  }}
                >
                  {formatPercent(result)}
                </span>
              </div>
            ))}
          </div>
        </div>

        <ul className="ml-10 mt-3 grid gap-2 lg:gap-3" style={columns}>
          {view.results.map((result) => (
            <li key={result.id} className="group flex min-w-0 flex-col items-center gap-1.5 text-center">
              <IconTile id={result.id} />
              <span className="text-[11px] font-medium leading-tight text-stone-700">{result.label}</span>
              <span className="mt-auto font-mono text-[10px] tabular-nums text-stone-500">
                {result.hits}/{result.total}
                <span className="sr-only">, {formatPercent(result)}</span>
              </span>
            </li>
          ))}
        </ul>
      </div>

      {/* Rows on phones, where seven to nine upright bars do not fit */}
      <ul className="flex flex-col gap-3.5 sm:hidden">
        {view.results.map((result, index) => (
          <li key={result.id} className="group flex items-center gap-3">
            <IconTile id={result.id} />
            <div className="flex min-w-0 flex-1 flex-col gap-1.5">
              <div className="flex items-baseline justify-between gap-3">
                <span className="text-[12.5px] font-medium text-stone-700">{result.label}</span>
                <span className="shrink-0 font-mono text-[11px] tabular-nums text-stone-500">
                  {result.hits}/{result.total}{" "}
                  <span className="ml-1 font-medium text-stone-900">{formatPercent(result)}</span>
                </span>
              </div>
              <div aria-hidden="true" className="h-2 bg-stone-200/70">
                <div
                  className={`h-full min-w-[2px] origin-left motion-reduce:transition-none! ${barTone(result, view)}`}
                  style={{
                    width: barSize(result),
                    transform: isVisible ? "scaleX(1)" : "scaleX(0)",
                    transition: grow(index),
                  }}
                />
              </div>
            </div>
          </li>
        ))}
        {view.axisMax < 100 && (
          <li className="text-[11px] text-stone-500">A full bar is {view.axisMax}%.</li>
        )}
      </ul>
    </div>
  );
}

export function BenchmarkSection() {
  const [activeId, setActiveId] = useState<BenchmarkView["id"]>(BENCHMARK_VIEWS[0].id);
  const tabRefs = useRef<(HTMLButtonElement | null)[]>([]);
  const view = BENCHMARK_VIEWS.find((v) => v.id === activeId) ?? BENCHMARK_VIEWS[0];

  function onTabKeyDown(event: React.KeyboardEvent, index: number) {
    const last = BENCHMARK_VIEWS.length - 1;
    const target = {
      ArrowRight: index === last ? 0 : index + 1,
      ArrowLeft: index === 0 ? last : index - 1,
      Home: 0,
      End: last,
    }[event.key];
    if (target === undefined) return;
    event.preventDefault();
    setActiveId(BENCHMARK_VIEWS[target].id);
    tabRefs.current[target]?.focus();
  }

  return (
    <section
      id="benchmarks"
      aria-label="Benchmarks"
      className="flex w-full scroll-mt-20 gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]"
    >
      {/* Side gutter left */}
      <div className="hidden h-full bg-stone-50 md:block" />

      {/* Main Content Container */}
      <div className="flex w-full min-w-0 flex-col gap-px bg-stone-200">
        {/* Result cards: each one switches the text and the chart below */}
        <div
          role="tablist"
          aria-label="Benchmark results"
          className="relative grid grid-cols-1 gap-2 bg-stone-50 p-2 sm:grid-cols-3"
        >
          <CornerDots />
          <div className="absolute inset-0 bg-grid-stone pointer-events-none" />

          {BENCHMARK_VIEWS.map((item, index) => {
            const isActive = item.id === view.id;
            return (
              <button
                key={item.id}
                ref={(el) => {
                  tabRefs.current[index] = el;
                }}
                id={`benchmark-tab-${item.id}`}
                role="tab"
                type="button"
                aria-selected={isActive}
                aria-controls="benchmark-panel"
                tabIndex={isActive ? 0 : -1}
                onClick={() => setActiveId(item.id)}
                onKeyDown={(event) => onTabKeyDown(event, index)}
                className={`group relative z-10 flex min-h-[120px] cursor-pointer flex-col items-start justify-between gap-2 rounded-xs border p-5 text-left transition-all hover:-translate-y-0.5 active:translate-y-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-03 ${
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
                  {item.tag}
                </span>
                <span className="font-sans text-[28px] font-normal leading-tight tabular-nums sm:text-[32px]">
                  {item.headline}
                </span>
                <span
                  className={`font-mono text-[10px] uppercase tracking-[0.08em] ${
                    isActive ? "text-stone-300" : "text-stone-500"
                  }`}
                >
                  {item.subtitle}
                </span>
              </button>
            );
          })}
        </div>

        {/* 2-Column Benchmark Content Grid */}
        <div
          id="benchmark-panel"
          role="tabpanel"
          aria-labelledby={`benchmark-tab-${view.id}`}
          className="grid w-full grid-cols-1 gap-px bg-stone-200 lg:min-h-[712px] lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] xl:min-h-[650px]"
        >
          {/* The minimum heights keep the page still when a shorter view is chosen */}
          {/* Left Column: heading, what was tested, and how to read it */}
          <div className="relative flex flex-col bg-stone-50 p-6 md:p-8 lg:p-10">
            <CornerDots />
            <div className="absolute inset-0 bg-grid-stone pointer-events-none" />

            <div className="relative z-10 flex flex-1 flex-col gap-5">
              <span className="font-mono text-[10px] uppercase tracking-[0.12em] text-stone-500 font-medium">
                Benchmark
              </span>

              <h2 className="max-w-md font-sans text-[26px] sm:text-[30px] lg:text-[34px] font-normal leading-[1.1] tracking-[-0.02em] text-stone-900">
                Rigorous evaluation on{" "}
                <ScrollHighlight bgClassName="bg-[#dbeafe]" borderClassName="border border-blue-200/60">
                  legal contracts
                </ScrollHighlight>
                .
              </h2>

              <p className="font-sans text-[14.5px] leading-relaxed text-stone-600 font-light">{view.summary}</p>

              <dl className="grid flex-1 grid-cols-2 gap-px border border-stone-200 bg-stone-200">
                {view.facts.map((fact) => (
                  <div key={fact.label} className="flex flex-col gap-1.5 bg-stone-50 p-3.5 sm:p-4">
                    <dt className="font-mono text-[9px] uppercase tracking-[0.12em] text-stone-500 font-medium">
                      {fact.label}
                    </dt>
                    <dd className="text-[13px] leading-snug tabular-nums text-stone-900">{fact.value}</dd>
                  </div>
                ))}
              </dl>

              <div className="rounded-xs border border-stone-200 bg-stone-100 p-3.5 sm:p-4">
                <h3 className="font-mono text-[9px] uppercase tracking-[0.12em] text-stone-500 font-medium">
                  Read this with care
                </h3>
                <p className="mt-1 text-[12.5px] leading-relaxed text-stone-700 font-light">{view.caution}</p>
              </div>

              <a
                href="https://github.com/ashmitrana24/Aeqi-v1/blob/main/docs/evaluation.md"
                target="_blank"
                rel="noopener noreferrer"
                className="group inline-flex w-fit items-center gap-1.5 font-mono text-[12px] uppercase tracking-[0.08em] text-stone-900 hover:text-stone-600 transition-colors"
              >
                Read the benchmark
                <ExternalLinkIcon className="size-2.5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
              </a>
            </div>
          </div>

          {/* Right Column: the measured results */}
          <div className="relative flex flex-col bg-stone-50 p-6 md:p-8 lg:p-10">
            <CornerDots />
            <BenchmarkChart key={view.id} view={view} />
          </div>
        </div>
      </div>

      {/* Side gutter right */}
      <div className="hidden h-full bg-stone-50 md:block" />
    </section>
  );
}
