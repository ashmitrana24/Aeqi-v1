"use client";

import React, { useState } from "react";
import { CHECK_GROUPS, type CheckGroupId } from "@/lib/constants/checks";
import { FOCUS, Panel } from "./SiteShell";
import { bringIntoView } from "./bringIntoView";
import { useTabKeys } from "./useTabKeys";

/** Pick a group, then a check, and see what raises it and what to do about it. */
export function ChecksExplorer() {
  const [groupId, setGroupId] = useState<CheckGroupId>("file");
  const [checkId, setCheckId] = useState(CHECK_GROUPS[0].checks[0].id);
  const group = CHECK_GROUPS.find((g) => g.id === groupId) ?? CHECK_GROUPS[0];
  const check = group.checks.find((c) => c.id === checkId) ?? group.checks[0];

  function selectGroup(index: number) {
    setGroupId(CHECK_GROUPS[index].id);
    setCheckId(CHECK_GROUPS[index].checks[0].id);
  }
  const groupKeys = useTabKeys(CHECK_GROUPS.length, selectGroup);
  const checkKeys = useTabKeys(group.checks.length, (index) => setCheckId(group.checks[index].id));

  return (
    <>
      <div role="tablist" aria-label="What is checked" className="grid grid-cols-1 gap-2 bg-stone-50 p-2 sm:grid-cols-3">
        {CHECK_GROUPS.map((item, index) => {
          const active = item.id === group.id;
          return (
            <button
              key={item.id}
              ref={groupKeys.setRef(index)}
              type="button"
              role="tab"
              id={`group-${item.id}`}
              aria-selected={active}
              aria-controls="checks-panel"
              tabIndex={active ? 0 : -1}
              onClick={() => selectGroup(index)}
              onKeyDown={(event) => groupKeys.onKeyDown(event, index)}
              className={`flex cursor-pointer flex-col items-start gap-2 rounded-xs border p-5 text-left transition-all hover:-translate-y-0.5 active:translate-y-0 ${FOCUS} ${
                active
                  ? "border-stone-900 bg-stone-900 text-stone-50 shadow-sm"
                  : "border-stone-300 bg-stone-50 text-stone-900 shadow-2xs hover:border-stone-500 hover:bg-white"
              }`}
            >
              <span className="flex w-full items-baseline justify-between gap-3">
                <span className="text-[20px] font-normal tracking-[-0.01em]">{item.name}</span>
                <span className={`font-mono text-[12px] tabular-nums ${active ? "text-stone-300" : "text-stone-500"}`}>
                  {item.checks.length} checks
                </span>
              </span>
              <span className={`text-[13.5px] font-light leading-snug ${active ? "text-stone-300" : "text-stone-600"}`}>
                {item.summary}
              </span>
            </button>
          );
        })}
      </div>

      <div
        id="checks-panel"
        role="tabpanel"
        aria-labelledby={`group-${group.id}`}
        className="grid grid-cols-1 gap-px bg-stone-200 lg:min-h-[640px] lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]"
      >
        <div
          role="tablist"
          aria-orientation="vertical"
          aria-label={`${group.name}: checks`}
          className="flex flex-col gap-px bg-stone-200"
        >
          {group.checks.map((item, index) => {
            const active = item.id === check.id;
            return (
              <button
                key={item.id}
                ref={checkKeys.setRef(index)}
                type="button"
                role="tab"
                id={`check-${item.id}`}
                aria-selected={active}
                aria-controls="check-detail"
                tabIndex={active ? 0 : -1}
                onClick={() => {
                  setCheckId(item.id);
                  bringIntoView("checks-detail-area");
                }}
                onKeyDown={(event) => checkKeys.onKeyDown(event, index)}
                className={`relative flex min-h-12 cursor-pointer items-center py-3 pr-5 pl-7 text-left text-[14px] leading-snug transition-colors lg:flex-1 ${FOCUS} focus-visible:-outline-offset-2 ${
                  active ? "bg-white font-medium text-stone-900" : "bg-stone-50 text-stone-600 hover:bg-white hover:text-stone-900"
                }`}
              >
                <span
                  aria-hidden="true"
                  className={`absolute inset-y-0 left-0 w-[3px] origin-top bg-blue-03 transition-transform duration-300 ${
                    active ? "scale-y-100" : "scale-y-0"
                  }`}
                />
                {item.title}
              </button>
            );
          })}
        </div>

        <Panel id="checks-detail-area" className="flex flex-col">
          <div className="pointer-events-none absolute inset-0 bg-grid-stone" />
          <div
            key={check.id}
            id="check-detail"
            role="tabpanel"
            aria-labelledby={`check-${check.id}`}
            className="relative z-10 flex flex-1 flex-col gap-6 lg:justify-center"
          >
            <figure className="rounded-xs border border-stone-300 bg-white p-5 shadow-xs sm:p-7">
              <figcaption className="text-[12px] text-stone-500">Made-up example</figcaption>
              <p className="mt-3 text-[17px] leading-relaxed text-stone-800 sm:text-[19px]">
                {check.example[0]}
                <span className="relative inline box-decoration-clone rounded-xs bg-amber-100 px-1 py-0.5 text-stone-950 ring-1 ring-amber-300 transition-opacity duration-500 starting:opacity-0">
                  {check.example[1]}
                </span>
                {check.example[2]}
              </p>
            </figure>

            <h3 className="text-[22px] font-normal leading-tight tracking-[-0.02em] text-stone-900">{check.title}</h3>
            <dl className="grid gap-px border border-stone-200 bg-stone-200 sm:grid-cols-2">
              <div className="bg-stone-50 p-4">
                <dt className="text-[12.5px] font-medium text-stone-900">What it means</dt>
                <dd className="mt-1 text-[14px] leading-relaxed text-stone-600">{check.meaning}</dd>
              </div>
              <div className="bg-stone-50 p-4">
                <dt className="text-[12.5px] font-medium text-stone-900">What to do</dt>
                <dd className="mt-1 text-[14px] leading-relaxed text-stone-600">{check.look}</dd>
              </div>
            </dl>
            <p className="text-[13px] leading-relaxed text-stone-500">
              {check.limit ? `${check.limit}` : `Can raise the ${group.score.toLowerCase()}.`}
            </p>
          </div>
        </Panel>
      </div>
    </>
  );
}
