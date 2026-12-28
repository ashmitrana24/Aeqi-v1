"use client";

import React, { useEffect, useRef, useState } from "react";
import { formatPercent, percent } from "@/lib/constants/benchmarks";

export interface BarRow {
  id: string;
  label: string;
  hits: number;
  total: number;
  note?: string;
}

/**
 * Measured counts as horizontal bars. The bars are drawn at full length by default and
 * only grow in when they start below the fold, so nothing is missing without scripts.
 */
export function ResultBars({
  rows,
  strongAt,
  axisMax = 100,
  columns = 1,
}: {
  rows: BarRow[];
  strongAt?: number;
  axisMax?: number;
  columns?: 1 | 2;
}) {
  const ref = useRef<HTMLUListElement>(null);
  const [grown, setGrown] = useState(true);

  useEffect(() => {
    if (!ref.current) return;
    const observer = new IntersectionObserver(([entry]) => {
      setGrown(entry.isIntersecting);
      if (entry.isIntersecting) observer.disconnect();
    });
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);

  return (
    <ul ref={ref} className={`grid gap-x-10 gap-y-5 ${columns === 2 ? "sm:grid-cols-2" : ""}`}>
      {rows.map((row, index) => (
        <li key={row.id} className="flex flex-col gap-1.5">
          <div className="flex items-baseline justify-between gap-4">
            <span className="text-[13.5px] font-medium text-stone-800">{row.label}</span>
            <span className="shrink-0 font-mono text-[11px] tabular-nums text-stone-500">
              {row.hits}/{row.total} <span className="ml-1 font-medium text-stone-900">{formatPercent(row)}</span>
            </span>
          </div>
          <div aria-hidden="true" className="h-2 bg-stone-200/70">
            <div
              className={`h-full min-w-[2px] origin-left ${
                strongAt === undefined || percent(row) >= strongAt ? "bg-stone-900" : "bg-stone-400"
              }`}
              style={{
                width: `${(percent(row) / axisMax) * 100}%`,
                transform: grown ? "scaleX(1)" : "scaleX(0)",
                transition: grown ? `transform 0.7s cubic-bezier(0.16, 1, 0.3, 1) ${index * 0.04}s` : "none",
              }}
            />
          </div>
          {row.note && <p className="text-[12px] leading-snug text-stone-500">{row.note}</p>}
        </li>
      ))}
    </ul>
  );
}
