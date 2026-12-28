"use client";

import React, { useState } from "react";
import { STRONG_RESULT_PERCENT } from "@/lib/constants/benchmarks";
import { RESULT_SETS } from "@/lib/constants/more-benchmarks";
import { ResultBars } from "./ResultBars";
import { FOCUS, Panel } from "./SiteShell";
import { useTabKeys } from "./useTabKeys";

export function MoreResults() {
  const [index, setIndex] = useState(0);
  const set = RESULT_SETS[index];
  const keys = useTabKeys(RESULT_SETS.length, setIndex);

  return (
    <div className="grid grid-cols-1 gap-px bg-stone-200 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      <div className="flex min-w-0 flex-col gap-px bg-stone-200">
        <div role="tablist" aria-label="More results" className="grid grid-cols-3 gap-px bg-stone-200">
          {RESULT_SETS.map((item, i) => (
            <button
              key={item.id}
              ref={keys.setRef(i)}
              type="button"
              role="tab"
              id={`result-tab-${item.id}`}
              aria-selected={i === index}
              aria-controls="result-panel"
              tabIndex={i === index ? 0 : -1}
              onClick={() => setIndex(i)}
              onKeyDown={(event) => keys.onKeyDown(event, i)}
              className={`relative min-h-14 cursor-pointer px-3 py-3 text-[13px] leading-tight transition-colors sm:text-[14px] ${FOCUS} focus-visible:-outline-offset-2 ${
                i === index ? "bg-(--hue-wash) font-medium text-(--hue-ink)" : "bg-stone-50 text-stone-600 hover:bg-white hover:text-stone-900"
              }`}
            >
              {item.name}
              <span
                aria-hidden="true"
                className={`absolute inset-x-0 bottom-0 h-[3px] origin-left bg-blue-03 transition-transform duration-300 ${
                  i === index ? "scale-x-100" : "scale-x-0"
                }`}
              />
            </button>
          ))}
        </div>
        <Panel className="flex flex-1 flex-col gap-5">
          <h3 className="text-[24px] font-normal leading-tight tracking-[-0.02em] text-stone-900">{set.headline}</h3>
          <p className="text-[14.5px] font-light leading-relaxed text-stone-600">{set.summary}</p>
          <div className="hue-apricot rounded-xs border border-(--hue-line) bg-(--hue-wash) p-4">
            <h4 className="text-[13px] font-medium text-(--hue-ink)">Read this with care</h4>
            <p className="mt-1 text-[13px] leading-relaxed text-stone-700">{set.caution}</p>
          </div>
          <p className="mt-auto border-t border-stone-200 pt-4 text-[13px] text-stone-500">
            Measured <span className="text-stone-900">{set.measured}</span>
          </p>
        </Panel>
      </div>

      <Panel>
        <div id="result-panel" role="tabpanel" aria-labelledby={`result-tab-${set.id}`} className="flex flex-col gap-6">
          <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2 text-[13px]">
            <p className="font-medium text-stone-900">{set.measures}</p>
            <p className="flex gap-4 text-stone-500">
              <span className="inline-flex items-center gap-1.5">
                <span aria-hidden="true" className="size-2 bg-blue-03" />
                {STRONG_RESULT_PERCENT}% or more
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span aria-hidden="true" className="size-2 bg-apricot-03" />
                Below {STRONG_RESULT_PERCENT}%
              </span>
            </p>
          </div>
          <ResultBars key={set.id} rows={set.rows} strongAt={STRONG_RESULT_PERCENT} columns={set.rows.length > 8 ? 2 : 1} />
        </div>
      </Panel>
    </div>
  );
}
