"use client";

import React from "react";
import { CornerDots, ShieldCheckIcon } from "./Icons";
import { DISCLAIMERS, PRODUCT_NAME } from "@/lib/constants/disclaimers";
import { ScrollHighlight } from "./ScrollHighlight";

export function LimitsSection() {
  const limitsList = [
    {
      title: "English Language Only",
      description: DISCLAIMERS.LIMITS.LANGUAGE,
      tag: "SCOPE",
    },
    {
      title: "No Scanned Files Yet",
      description: DISCLAIMERS.LIMITS.SCANNED_PDFS,
      tag: "SCANS",
    },
    {
      title: "Human Review Required",
      description: DISCLAIMERS.LIMITS.NOT_LEGAL_ADVICE,
      tag: "ADVISORY",
    },
    {
      title: "File Format & Boundaries",
      description: DISCLAIMERS.LIMITS.FILE_SIZE,
      tag: "INGESTION",
    },
  ];

  return (
    <section
      id="limits"
      aria-label="System Limits and Disclaimers"
      className="hue-sky flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]"
    >
      {/* Side gutter left */}
      <div className="hidden h-full bg-stone-50 md:block" />

      {/* Main Content Container */}
      <div className="flex w-full flex-col gap-px bg-stone-200">
        {/* Section Header Card */}
        <div className="relative flex w-full flex-col items-center justify-center gap-5 bg-stone-50 px-6 py-12 text-center md:px-12 md:py-16">
          <CornerDots />

          {/* Badge: ● SYSTEM LIMITS */}
          <div className="flex w-fit items-center gap-2 rounded-xs border border-stone-300 bg-stone-50 px-2.5 py-0.5 text-stone-700 shadow-2xs">
            <div aria-hidden="true" className="size-2 rounded-full bg-blue-03" />
            <p className="font-mono text-[11px] uppercase tracking-wider font-medium">
              TRANSPARENCY &amp; LIMITS
            </p>
          </div>

          <h2 className="max-w-2xl font-sans text-[28px] sm:text-[36px] lg:text-[42px] font-normal leading-[1.15] tracking-[-0.025em] text-stone-900">
            Clear capabilities,{" "}
            <ScrollHighlight>
              explicit boundaries
            </ScrollHighlight>
            .
          </h2>

          <p className="max-w-2xl text-[15px] md:text-[16px] text-stone-600 font-light leading-relaxed">
            {PRODUCT_NAME} is an educational and forensic research tool that flags anomalies for human review.
            We publish our known boundaries openly so counsel and operators can make informed decisions.
          </p>
        </div>

        {/* 4-Box Technical Limits Grid */}
        <div className="grid grid-cols-1 gap-px bg-stone-200 sm:grid-cols-2 lg:grid-cols-4">
          {limitsList.map((item) => (
            <div
              key={item.title}
              className="relative flex flex-col justify-between gap-4 bg-stone-50 p-6 transition-colors duration-300 hover:bg-(--hue-wash) sm:p-8"
            >
              <CornerDots />
              <div className="flex flex-col gap-3">
                <span className="font-mono text-[10px] uppercase tracking-[0.12em] text-(--hue-ink) font-medium">
                  {item.tag}
                </span>
                <h3 className="font-sans text-[17px] sm:text-[18px] font-medium text-stone-900 tracking-[-0.01em]">
                  {item.title}
                </h3>
                <p className="text-[13.5px] leading-relaxed text-stone-600 font-light">
                  {item.description}
                </p>
              </div>
            </div>
          ))}
        </div>

        {/* Formal Legal Advisory Banner */}
        <div className="hue-apricot relative flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 bg-(--hue-wash) p-6 md:px-8 md:py-5 border-t border-stone-200">
          <CornerDots />
          <div className="flex items-center gap-3">
            <div className="flex size-7 shrink-0 items-center justify-center rounded-xs border border-(--hue-line) bg-(--hue-tint) text-(--hue-ink) shadow-2xs">
              <ShieldCheckIcon className="size-4" />
            </div>
            <p className="text-[13px] text-stone-700 leading-normal font-light">
              <strong className="font-medium text-stone-900">Important Advisory: </strong>
              {DISCLAIMERS.STUDENT_PROJECT}
            </p>
          </div>
        </div>
      </div>

      {/* Side gutter right */}
      <div className="hidden h-full bg-stone-50 md:block" />
    </section>
  );
}
