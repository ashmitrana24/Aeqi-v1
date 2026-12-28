"use client";

import React, { useState } from "react";
import { FOCUS } from "./SiteShell";
import { useTabKeys } from "./useTabKeys";

const PAIRS = [
  {
    topic: "A changed date",
    never: "Someone tampered with this contract.",
    says: "Page 1 changed after the file was made. The date was 2024-02-07 and is now 2025-02-07.",
  },
  {
    topic: "A clean file",
    never: "This contract is safe to sign.",
    says: "No findings. These checks did not find a problem. They cannot prove that a contract is genuine.",
  },
  {
    topic: "An odd clause",
    never: "You should refuse this clause.",
    says: "Only one party gives an indemnity. Check whether the other party should give one too.",
  },
];

/** What a report never claims, crossed out, and what it says instead. */
export function WordingPairs() {
  const [index, setIndex] = useState(0);
  const pair = PAIRS[index];
  const keys = useTabKeys(PAIRS.length, setIndex);

  return (
    <div className="rounded-xs border border-stone-300 bg-white shadow-sm">
      <div role="tablist" aria-label="How a report is worded" className="grid grid-cols-3 gap-px border-b border-stone-200 bg-stone-200">
        {PAIRS.map((item, i) => (
          <button
            key={item.topic}
            ref={keys.setRef(i)}
            type="button"
            role="tab"
            id={`pair-${i}`}
            aria-selected={i === index}
            aria-controls="pair-panel"
            tabIndex={i === index ? 0 : -1}
            onClick={() => setIndex(i)}
            onKeyDown={(event) => keys.onKeyDown(event, i)}
            className={`min-h-12 cursor-pointer px-2 py-3 text-[13px] leading-tight transition-colors ${FOCUS} focus-visible:-outline-offset-2 ${
              i === index ? "bg-blue-04 text-white" : "bg-stone-50 text-stone-600 hover:text-stone-900"
            }`}
          >
            {item.topic}
          </button>
        ))}
      </div>
      <div key={index} id="pair-panel" role="tabpanel" aria-labelledby={`pair-${index}`} className="flex min-h-[250px] flex-col gap-6 p-6 sm:p-8">
        <div>
          <p className="text-[13px] text-stone-500">Aeqi never says</p>
          <p className="mt-1.5 text-[18px] leading-snug text-stone-500">
            {/* Drawn as a background so that it crosses out every line when the text wraps. */}
            <span className="bg-[linear-gradient(var(--color-red-600),var(--color-red-600))] bg-[length:100%_1.5px] bg-[position:0_55%] bg-no-repeat transition-[background-size] delay-200 duration-500 ease-out motion-reduce:transition-none starting:bg-[length:0%_1.5px]">
              {pair.never}
            </span>
          </p>
        </div>
        <div className="transition-[translate,opacity] delay-500 duration-500 motion-reduce:transition-none starting:translate-y-2 starting:opacity-0">
          <p className="text-[13px] text-stone-500">It says</p>
          <p className="mt-1.5 text-[18px] leading-relaxed text-stone-900">{pair.says}</p>
        </div>
      </div>
    </div>
  );
}
