"use client";

import React, { useState } from "react";
import { Download } from "lucide-react";
import { SAMPLES, type SampleFinding } from "@/lib/constants/samples";
import { ButtonLink, FOCUS, Panel } from "./SiteShell";
import { useTabKeys } from "./useTabKeys";

const SEVERITY: Record<SampleFinding["severity"], string> = {
  critical: "border-red-200 bg-red-50 text-red-700",
  high: "border-orange-200 bg-orange-50 text-orange-700",
  medium: "border-amber-200 bg-amber-50 text-amber-700",
  low: "border-stone-200 bg-stone-50 text-stone-700",
};

/** Three real sample files: read the page as printed, or with the findings marked. */
export function SamplesExplorer() {
  const [index, setIndex] = useState(0);
  const [checked, setChecked] = useState(true);
  const [active, setActive] = useState<number | null>(null);
  const sample = SAMPLES[index];
  const keys = useTabKeys(SAMPLES.length, select);

  function select(next: number) {
    setIndex(next);
    setActive(null);
  }

  return (
    <>
      <div role="tablist" aria-label="Sample contracts" className="grid grid-cols-1 gap-2 bg-stone-50 p-2 sm:grid-cols-3">
        {SAMPLES.map((item, i) => {
          const selected = i === index;
          return (
            <button
              key={item.file}
              ref={keys.setRef(i)}
              type="button"
              role="tab"
              id={`sample-tab-${i}`}
              aria-selected={selected}
              aria-controls="sample-panel"
              tabIndex={selected ? 0 : -1}
              onClick={() => select(i)}
              onKeyDown={(event) => keys.onKeyDown(event, i)}
              className={`flex cursor-pointer flex-col items-start gap-1.5 rounded-xs border p-5 text-left transition-all hover:-translate-y-0.5 active:translate-y-0 ${FOCUS} ${
                selected
                  ? "border-stone-900 bg-stone-900 text-stone-50 shadow-sm"
                  : "border-stone-300 bg-stone-50 text-stone-900 shadow-2xs hover:border-stone-500 hover:bg-white"
              }`}
            >
              <span className="text-[19px] tracking-[-0.01em]">{item.name}</span>
              <span className={`text-[13.5px] font-light ${selected ? "text-stone-300" : "text-stone-600"}`}>
                {item.hint}
              </span>
            </button>
          );
        })}
      </div>

      <div
        id="sample-panel"
        role="tabpanel"
        aria-labelledby={`sample-tab-${index}`}
        className="grid grid-cols-1 gap-px bg-stone-200 lg:min-h-[620px] lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]"
      >
        <Panel className="flex flex-col gap-5">
          <div className="pointer-events-none absolute inset-0 bg-grid-stone" />
          <div className="relative z-10 flex flex-wrap items-center justify-between gap-3">
            <div role="group" aria-label="View" className="flex rounded-md border border-stone-300 bg-stone-100 p-0.5">
              {[
                [false, "As printed"],
                [true, "As checked"],
              ].map(([value, label]) => (
                <button
                  key={String(label)}
                  type="button"
                  aria-pressed={checked === value}
                  onClick={() => setChecked(value as boolean)}
                  className={`cursor-pointer rounded-[5px] px-3.5 py-2 text-[13px] transition-colors ${FOCUS} ${
                    checked === value ? "bg-stone-900 text-stone-50" : "text-stone-600 hover:text-stone-900"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
            <p className="text-[12.5px] text-stone-500">
              Extract. The file has {sample.pages} pages.
            </p>
          </div>

          <div
            key={sample.file}
            className="relative z-10 flex flex-1 flex-col gap-5 rounded-xs border border-stone-300 bg-white p-6 shadow-sm transition-[translate,opacity] duration-500 starting:translate-y-2 starting:opacity-0 sm:p-9"
          >
            <p className="text-center text-[15px] font-semibold text-stone-900">{sample.title}</p>
            {sample.sheet.map((line, lineIndex) => (
              <div
                key={lineIndex}
                className={`text-[14.5px] leading-[1.9] text-stone-800 transition-opacity duration-500 ${
                  line.hidden ? `${checked ? "opacity-100" : "opacity-0"} border-l-2 border-amber-400 pl-4` : ""
                }`}
                aria-hidden={line.hidden && !checked ? true : undefined}
              >
                {line.heading && <p className="font-semibold text-stone-900">{line.heading}</p>}
                {line.hidden && <p className="text-[12px] text-amber-800">Hidden in the file</p>}
                <p className="whitespace-pre-wrap">
                  {line.parts.map((part, partIndex) =>
                    part.finding === undefined ? (
                      <span key={partIndex}>{part.text}</span>
                    ) : (
                      <span
                        key={partIndex}
                        onMouseEnter={() => setActive(part.finding!)}
                        onMouseLeave={() => setActive(null)}
                        className={`box-decoration-clone rounded-xs px-0.5 py-0.5 transition-colors duration-300 ${
                          !checked ? "" : active === part.finding ? "bg-amber-300" : "bg-amber-100"
                        }`}
                      >
                        {part.text}
                      </span>
                    ),
                  )}
                </p>
              </div>
            ))}
          </div>
        </Panel>

        <Panel className="flex flex-col gap-6">
          <div className="flex items-end justify-between gap-4 border-b border-stone-200 pb-5">
            <div>
              <h3 className="text-[14px] font-medium text-stone-900">Integrity score</h3>
              <p className="mt-0.5 text-[13px] text-stone-500">0 to 100. Higher means more to check.</p>
            </div>
            <p className="text-[40px] leading-none tracking-[-0.03em] tabular-nums text-stone-900">
              {sample.score}
              <span className="ml-2 text-[15px] tracking-normal text-stone-500">{sample.band}</span>
            </p>
          </div>

          {sample.findings.length === 0 ? (
            <p className="flex-1 text-[14.5px] leading-relaxed text-stone-600">
              No findings. That means none of the checks found a problem in this file. It does not prove that a contract
              is genuine or fair.
            </p>
          ) : (
            <ul className="flex flex-1 flex-col gap-2">
              {sample.findings.map((finding, i) => (
                <li
                  key={i}
                  onMouseEnter={() => setActive(i)}
                  onMouseLeave={() => setActive(null)}
                  className={`rounded-xs border p-4 transition-colors ${
                    active === i && checked ? "border-amber-400 bg-amber-50" : "border-stone-200 bg-white"
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <h4 className="text-[14px] font-medium leading-snug text-stone-900">{finding.title}</h4>
                    <span className={`shrink-0 rounded-xs border px-1.5 py-0.5 text-[11px] capitalize ${SEVERITY[finding.severity]}`}>
                      {finding.severity}
                    </span>
                  </div>
                  <p className="mt-1 text-[13.5px] leading-relaxed text-stone-600">{finding.detail}</p>
                </li>
              ))}
            </ul>
          )}

          <ButtonLink href={`/samples/${sample.file}`} variant="secondary" download>
            <Download aria-hidden="true" className="size-4" />
            Download this PDF
          </ButtonLink>
        </Panel>
      </div>
    </>
  );
}
