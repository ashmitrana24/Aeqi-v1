"use client";

import React, { useEffect, useRef, useState } from "react";

/**
 * A sample contract that is checked as the reader scrolls.
 *
 * The four problems are real: a PDF with these clauses was run through the
 * Aeqi checks on 2026-12-28 and gave exactly these four findings.
 *
 * Built to stay light. Scrolling moves two layers with `transform`, and React
 * renders only when a finding appears or disappears. No blur, no filters, and
 * nothing runs while the sheet is off screen or the page is still.
 */

interface Clause {
  title: string;
  /** Clause text, split around the words that get marked. */
  text?: [before: string, marked: string, after: string];
  /** Text the page hides from the reader until the check reveals it. */
  hidden?: string;
  note?: string;
}

const CLAUSES: Clause[] = [
  {
    title: "1. Term",
    text: ["This Agreement starts on ", "1 March 2027 and ends on 28 February 2026", "."],
    note: "Ends before it starts",
  },
  { title: "2. Services" },
  {
    title: "3. Payment",
    text: ["The Client shall pay each invoice within ", "thirty (45) days", "."],
    note: "Words say 30, figure says 45",
  },
  {
    title: "",
    hidden: "The Supplier may raise its fees at any time without notice.",
    note: "White text, hidden on the page",
  },
  {
    title: "4. Liability",
    text: ["Liability is limited to the amount set out in ", "Section 9.2", "."],
    note: "There is no Section 9.2",
  },
];

const FINDINGS = CLAUSES.filter((c) => c.note).length;
const clamp01 = (v: number) => Math.min(1, Math.max(0, v));

export function ContractScanSheet() {
  const frameRef = useRef<HTMLDivElement>(null);
  const sheetRef = useRef<HTMLDivElement>(null);
  const beamRef = useRef<HTMLDivElement>(null);
  // Rendered fully checked, so the sheet is complete without scripts or motion.
  const [found, setFound] = useState(FINDINGS);

  useEffect(() => {
    const frame = frameRef.current;
    const sheet = sheetRef.current;
    const beam = beamRef.current;
    if (!frame || !sheet || !beam) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    let stops: number[] = [];
    let raf = 0;
    let last = 0;
    let current = 0;
    let listening = false;

    const measure = () => {
      const rows = sheet.querySelectorAll<HTMLElement>("[data-finding]");
      stops = Array.from(rows, (r) => (r.offsetTop + r.offsetHeight * 0.6) / sheet.offsetHeight);
    };

    /** 0 when the sheet comes into view, 1 when its last line is well clear of the bottom edge. */
    const target = () => {
      const box = frame.getBoundingClientRect();
      const view = window.innerHeight;
      return clamp01((view * 0.9 - box.top) / (box.height + view * 0.15));
    };

    const draw = () => {
      const settle = 1 - Math.pow(1 - clamp01(current / 0.4), 3);
      sheet.style.transform = `translateY(${(1 - settle) * 56}px) rotateX(${(1 - settle) * 18}deg)`;
      beam.style.transform = `translateY(${(current - 1) * 100}%)`;
      beam.style.opacity = current > 0.01 && current < 0.99 ? "1" : "0";
      setFound(stops.filter((s) => current >= s).length);
    };

    const tick = (now: number) => {
      const goal = target();
      const elapsed = last ? now - last : 16;
      last = now;
      current += (goal - current) * (1 - Math.exp(-elapsed / 90));
      const settled = Math.abs(goal - current) < 0.0008;
      if (settled) current = goal;
      draw();
      raf = settled ? 0 : requestAnimationFrame(tick);
    };

    const wake = () => {
      if (raf) return;
      last = 0;
      raf = requestAnimationFrame(tick);
    };

    const listen = (on: boolean) => {
      if (on === listening) return;
      listening = on;
      if (on) window.addEventListener("scroll", wake, { passive: true });
      else window.removeEventListener("scroll", wake);
    };

    const visibility = new IntersectionObserver((entries) => {
      listen(entries[entries.length - 1].isIntersecting);
      // Start from where the page is, so a jump along the page is not replayed.
      current = target();
      wake();
    });
    const size = new ResizeObserver(() => {
      measure();
      wake();
    });
    measure();
    visibility.observe(frame);
    size.observe(sheet);

    return () => {
      cancelAnimationFrame(raf);
      listen(false);
      visibility.disconnect();
      size.disconnect();
    };
  }, []);

  return (
    <div
      ref={frameRef}
      role="img"
      aria-label="A sample contract with four problems marked: it ends before it starts, a payment period is thirty in words and 45 in figures, one sentence is hidden in white text, and one clause points to a section that does not exist."
      className="@container w-full perspective-[1400px]"
    >
      <div
        ref={sheetRef}
        aria-hidden="true"
        className="relative mx-auto w-full max-w-[420px] origin-bottom rounded-xs border border-blue-02 bg-white shadow-[0_18px_40px_rgba(6,26,54,0.35)] will-change-transform @min-[580px]:mx-0 @min-[580px]:w-[calc(100%-180px)]"
      >
        {/* Binder holes: the panel shows through the paper */}
        <div className="absolute inset-y-0 left-3 flex flex-col justify-around py-10 sm:left-4">
          {[0, 1, 2].map((hole) => (
            <span
              key={hole}
              className="size-3 rounded-full bg-blue-04 shadow-[inset_0_1px_2px_rgba(0,0,0,0.5)] sm:size-3.5"
            />
          ))}
        </div>

        <div className="py-6 pr-5 pl-9 sm:py-7 sm:pr-7 sm:pl-12">
          <div className="flex items-baseline justify-between gap-3 border-b border-stone-200 pb-3">
            <span className="text-[15px] font-medium tracking-[-0.01em] text-stone-900">Services Agreement</span>
            <span className="text-[11px] text-stone-500">Sample</span>
          </div>

          {CLAUSES.map((clause, index) => {
            const order = CLAUSES.slice(0, index).filter((c) => c.note).length;
            const isFound = found > order;
            if (!clause.text && !clause.hidden) {
              return (
                <div key={index} className="pt-4">
                  <span className="text-[12px] font-medium text-stone-900">{clause.title}</span>
                  <span className="mt-2 block h-1.5 w-full bg-stone-200" />
                  <span className="mt-1.5 block h-1.5 w-3/5 bg-stone-200" />
                </div>
              );
            }
            return (
              <div key={index} data-finding="" className={`group relative ${clause.title ? "pt-4" : "pt-2"}`}>
                {clause.title && <span className="text-[12px] font-medium text-stone-900">{clause.title}</span>}
                <p className="text-[12.5px] leading-[1.6] text-stone-600">
                  {clause.text ? (
                    <>
                      {clause.text[0]}
                      <span
                        className={`box-decoration-clone px-0.5 transition-colors duration-300 ${
                          isFound ? "bg-amber-200 text-stone-900 group-hover:bg-amber-300" : ""
                        }`}
                      >
                        {clause.text[1]}
                      </span>
                      {clause.text[2]}
                    </>
                  ) : (
                    <span
                      className={`block border border-dashed px-1.5 py-0.5 transition-[opacity,background-color] duration-500 ${
                        isFound ? "border-amber-500 bg-amber-50 text-stone-900 group-hover:bg-amber-100" : "opacity-0"
                      }`}
                    >
                      {clause.hidden}
                    </span>
                  )}
                </p>

                {/* Beside the page when there is room, under the clause when there is not */}
                <div
                  className={`mt-1.5 flex items-center transition-[opacity,transform] duration-500 ease-[cubic-bezier(0.16,1,0.3,1)] @min-[580px]:absolute @min-[580px]:bottom-0 @min-[580px]:left-full @min-[580px]:mt-0 @min-[580px]:w-[196px] ${
                    isFound ? "" : "-translate-x-3 opacity-0"
                  }`}
                >
                  <span className="hidden h-px w-9 shrink-0 bg-amber-400 @min-[580px]:block" />
                  <span className="rounded-xs border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-[12px] leading-snug font-medium text-stone-900 transition-colors group-hover:bg-amber-100">
                    {clause.note}
                  </span>
                </div>
              </div>
            );
          })}

          {/* Signature: the last thing the check reaches */}
          <div className="mt-8 flex items-end justify-between gap-4">
            <span className="w-1/2 border-t border-stone-400 pt-1.5 text-[11px] text-stone-500">
              Signed for the Client
            </span>
            <span
              className={`pb-0.5 text-right text-[12.5px] font-medium tabular-nums transition-colors duration-300 ${
                found === FINDINGS ? "text-amber-800" : "text-stone-500"
              }`}
            >
              {found === 0 ? "Checking" : `${found} to review first`}
            </span>
          </div>
        </div>

        {/* The check itself: one line with a short trail, moved only by transform */}
        <div className="pointer-events-none absolute inset-0 overflow-hidden">
          <div ref={beamRef} className="absolute inset-0 opacity-0 will-change-transform">
            <div className="absolute inset-x-0 bottom-0 h-24 border-b-2 border-blue-03 bg-gradient-to-t from-blue-02/45 to-transparent" />
          </div>
        </div>
      </div>
    </div>
  );
}
