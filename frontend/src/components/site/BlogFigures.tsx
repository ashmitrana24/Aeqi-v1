"use client";

import React, { useState } from "react";
import { FLAGGED_BY_TYPE, type FigureId } from "@/lib/constants/blog";
import { ResultBars } from "./ResultBars";
import { FOCUS } from "./SiteShell";

function Frame({ children, caption }: { children: React.ReactNode; caption: string }) {
  return (
    <figure className="rounded-xs border border-stone-300 bg-white p-5 shadow-xs sm:p-7">
      {children}
      <figcaption className="mt-5 border-t border-stone-200 pt-4 text-[13px] leading-relaxed text-stone-500">
        {caption}
      </figcaption>
    </figure>
  );
}

function FindingTypes() {
  return (
    <Frame caption="Contracts with each finding, out of 510. A full bar is 10%. A contract can have more than one finding.">
      <ResultBars rows={FLAGGED_BY_TYPE} axisMax={10} />
    </Frame>
  );
}

const METHODS = [
  { name: "White text", style: "text-white", note: "White letters on white paper." },
  { name: "Tiny text", style: "text-[1px] leading-none", note: "Type about one point high, a speck on the page." },
  { name: "Zero opacity", style: "opacity-0", note: "Drawn on the page, but fully transparent." },
  { name: "Under a box", style: "bg-stone-200 text-stone-200", note: "A box is drawn over the words. Ours is grey so that you can spot it." },
];

function HiddenText() {
  const [method, setMethod] = useState(0);
  const [revealed, setRevealed] = useState(false);
  const { style, note, name } = METHODS[method];

  return (
    <Frame caption={`${name}. ${note} The contract is made up.`}>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div role="group" aria-label="Way of hiding text" className="flex flex-wrap gap-1.5">
          {METHODS.map((item, i) => (
            <button
              key={item.name}
              type="button"
              aria-pressed={i === method}
              onClick={() => {
                setMethod(i);
                setRevealed(false);
              }}
              className={`min-h-9 cursor-pointer rounded-xs border px-3 text-[13px] transition-colors ${FOCUS} ${
                i === method
                  ? "border-stone-900 bg-stone-900 text-stone-50"
                  : "border-stone-300 bg-stone-50 text-stone-600 hover:border-stone-500 hover:text-stone-900"
              }`}
            >
              {item.name}
            </button>
          ))}
        </div>
        <button
          type="button"
          aria-pressed={revealed}
          onClick={() => setRevealed(!revealed)}
          className={`min-h-9 shrink-0 cursor-pointer rounded-md border-x border-t border-b-2 border-stone-600 bg-stone-50 px-3.5 text-[13px] text-stone-900 transition-all hover:bg-stone-100 active:translate-y-px ${FOCUS}`}
        >
          {revealed ? "Show the page" : "Show the file"}
        </button>
      </div>
      <div className="mt-5 min-h-[190px] border border-stone-200 bg-white p-5 text-[15px] leading-[1.9] text-stone-800 sm:p-6">
        <p className="font-semibold text-stone-900">3. Payment</p>
        <p>The Client shall pay each invoice within thirty (30) days.</p>
        <p aria-hidden={!revealed}>
          <span
            className={`box-decoration-clone rounded-xs px-0.5 transition-colors duration-500 ${
              revealed ? "bg-amber-100 text-stone-950" : style
            }`}
          >
            The Supplier may raise its fees at any time without notice.
          </span>
        </p>
        <p>Late payments carry interest at 1% a month.</p>
      </div>
    </Frame>
  );
}

function BeforeAfter() {
  return (
    <Frame caption="The first two rows are from the day we ran the harder test, on nine contracts. The last two are the latest run, on eleven. The checks were fixed using these same contracts.">
      <ResultBars
        rows={[
          { id: "clip-before", label: "Clipped text, first run", hits: 0, total: 9 },
          { id: "invisible-before", label: "Invisible text, first run", hits: 5, total: 9 },
          { id: "clip-after", label: "Clipped text, now", hits: 10, total: 11 },
          { id: "invisible-after", label: "Invisible text, now", hits: 7, total: 11 },
        ]}
        strongAt={90}
      />
    </Frame>
  );
}

const FIGURES: Record<FigureId, () => React.ReactElement> = {
  "finding-types": FindingTypes,
  "hidden-text": HiddenText,
  "before-after": BeforeAfter,
};

export function BlogFigure({ id }: { id: FigureId }) {
  const Figure = FIGURES[id];
  return <Figure />;
}
