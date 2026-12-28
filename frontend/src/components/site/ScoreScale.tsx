"use client";

import React, { useState } from "react";
import { SCORE_BANDS } from "@/lib/constants/score-bands";
import { FOCUS } from "./SiteShell";

const TONE = {
  low: "bg-emerald-600",
  medium: "bg-amber-500",
  high: "bg-red-600",
};
const MEANING = {
  low: "Little or nothing was flagged. Still read the contract.",
  medium: "Something needs a look before you sign.",
  high: "Go through the findings before anything else.",
};

/** Drag to see what a score means. The two scores use different limits. */
export function ScoreScale() {
  const [kind, setKind] = useState<keyof typeof SCORE_BANDS>("integrity");
  const [score, setScore] = useState(24);
  const { name, medium, high, exception } = SCORE_BANDS[kind];
  const band = score >= high ? "high" : score >= medium ? "medium" : "low";

  return (
    <div className="rounded-xs border border-stone-300 bg-white p-5 shadow-sm sm:p-7">
      <div role="group" aria-label="Score" className="flex rounded-md border border-stone-300 bg-stone-100 p-0.5">
        {(Object.keys(SCORE_BANDS) as (keyof typeof SCORE_BANDS)[]).map((key) => (
          <button
            key={key}
            type="button"
            aria-pressed={kind === key}
            onClick={() => setKind(key)}
            className={`flex-1 cursor-pointer rounded-[5px] px-3 py-2 text-[13px] transition-colors ${FOCUS} ${
              kind === key ? "bg-stone-900 text-stone-50" : "text-stone-600 hover:text-stone-900"
            }`}
          >
            {SCORE_BANDS[key].name}
          </button>
        ))}
      </div>

      <div className="mt-6 flex items-end justify-between gap-4">
        <p className="text-[56px] leading-none tracking-[-0.04em] tabular-nums text-stone-900">{score}</p>
        <p className="flex items-center gap-2 pb-1.5 text-[17px] capitalize text-stone-900">
          <span aria-hidden="true" className={`size-2.5 rounded-full transition-colors duration-300 ${TONE[band]}`} />
          {band}
        </p>
      </div>

      <input
        type="range"
        min={0}
        max={100}
        value={score}
        onChange={(event) => setScore(Number(event.target.value))}
        aria-label={`Example ${name.toLowerCase()}`}
        aria-valuetext={`${score}, ${band}`}
        className={`mt-6 h-6 w-full cursor-pointer accent-stone-900 ${FOCUS}`}
      />
      <div aria-hidden="true" className="mt-1 flex h-2 gap-px">
        <div className={`${TONE.low} transition-[width] duration-300`} style={{ width: `${medium}%` }} />
        <div className={`${TONE.medium} transition-[width] duration-300`} style={{ width: `${high - medium}%` }} />
        <div className={`${TONE.high} flex-1`} />
      </div>
      <p className="mt-3 text-[13px] leading-relaxed text-stone-500 sm:min-h-[42px]">
        Low below {medium}. Medium from {medium}. High from {high}. {exception}
      </p>
      <p aria-live="polite" className="mt-4 min-h-12 border-t border-stone-200 pt-4 text-[14.5px] leading-relaxed text-stone-700">
        {MEANING[band]}
      </p>
    </div>
  );
}
