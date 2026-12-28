"use client";

import React, { useState } from "react";
import Link from "next/link";
import { CornerDots, ExternalLinkIcon } from "./Icons";
import { HeroIsometricDrawing } from "./HeroIsometricDrawing";
import { ScrollHighlight } from "./ScrollHighlight";

const STEPS = [
  { name: "Upload", line: "agreement.pdf or agreement.docx, up to 25 MB" },
  { name: "Check", line: "hidden text, later edits, clashing amounts and dates" },
  { name: "Review", line: "each finding, highlighted on the contract page" },
  { name: "Compare", line: "version 1 against version 2, clause by clause" },
  { name: "Report", line: "a PDF that explains every finding" },
];

export function HeroSection() {
  const [step, setStep] = useState(0);
  const nextStep = () => setStep((s) => (s + 1) % STEPS.length);

  return (
    <section className="hue-sky flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]">
      {/* Side gutter left */}
      <div className="hidden h-full bg-stone-50 md:block" />

      {/* Main hero grid */}
      <div className="grid grid-cols-1 gap-px lg:grid-cols-2 w-full bg-stone-200">
        {/* Left Column: Heading, CTA buttons, steps */}
        <div className="flex flex-col gap-px bg-stone-200">
          {/* Main Title & Intro */}
          <div className="relative flex h-full flex-col justify-center gap-6 bg-stone-50 px-6 py-12 md:px-10 lg:gap-8 lg:px-12 lg:pt-28 lg:pb-20">
            <h1 className="font-sans text-[36px] sm:text-[46px] lg:text-[54px] font-normal tracking-[-0.03em] text-stone-900 leading-[1.08]">
              <ScrollHighlight
                className="-ml-2.5"
                bgClassName="bg-[#dbeafe]"
                borderClassName="border border-blue-200/60"
                delay={0.2}
              >
                Forensic-grade
              </ScrollHighlight>
              <br />
              contract verification
            </h1>
            <p className="max-w-xl text-base text-stone-600 leading-relaxed md:text-lg font-light tracking-[-0.01em]">
              Scan, inspect, and verify your critical contracts for potential anomalies and tampering.
              Flags suspicious alterations, numbering gaps, and structural inconsistencies for human review.
            </p>
          </div>

          {/* Action Buttons Row with 4 corner dots */}
          <div className="relative flex w-full flex-col sm:flex-row items-center gap-3 bg-(--hue-wash) px-6 py-5 md:gap-4 md:px-10">
            <CornerDots />
            <Link
              href="/login"
              className="flex h-12 w-full sm:w-auto sm:min-w-[170px] items-center justify-center rounded-md border-x border-t border-b-2 border-stone-950 bg-stone-900 px-5 font-mono text-[13px] uppercase tracking-[0.84px] text-stone-50 shadow-xs transition-all hover:border-blue-04 hover:bg-blue-03 hover:text-white active:translate-y-[1px] active:border-b"
            >
              Get started
            </Link>
            <Link
              href="#how-it-works"
              className="flex h-12 w-full sm:w-auto sm:min-w-[170px] items-center justify-center rounded-md border-x border-t border-b-2 border-stone-600 bg-stone-50 px-5 font-mono text-[13px] uppercase tracking-[0.84px] text-stone-800 shadow-xs transition-all hover:border-blue-03 hover:bg-white hover:text-blue-03 active:translate-y-[1px] active:border-b"
            >
              How it works
            </Link>
          </div>

          {/* The five steps, as tabs */}
          <div className="relative hidden w-full flex-col gap-3.5 bg-(--hue-wash) px-6 py-5 md:flex md:px-10 md:py-6">
            <CornerDots />
            <div className="flex items-center justify-between">
              <div
                className="flex items-center gap-5 font-mono text-[12px]"
                role="tablist"
                aria-label="How Aeqi works"
              >
                {STEPS.map(({ name }, index) => {
                  const isActive = step === index;
                  return (
                    <button
                      key={name}
                      type="button"
                      role="tab"
                      aria-selected={isActive}
                      onClick={() => setStep(index)}
                      className={`relative pb-1 text-left transition-colors cursor-pointer ${
                        isActive
                          ? "text-blue-03 font-medium"
                          : "text-stone-600 hover:text-blue-03"
                      }`}
                    >
                      {name}
                      {isActive && (
                        <span className="absolute right-0 bottom-0 left-0 h-[2px] bg-blue-03" />
                      )}
                    </button>
                  );
                })}
              </div>

              <a
                href="#limits"
                className="inline-flex items-center gap-1.5 font-mono text-[12px] text-stone-600 hover:text-blue-03 transition-colors"
              >
                View limits
                <ExternalLinkIcon className="size-2.5" />
              </a>
            </div>

            {/* What happens in the selected step */}
            <div className="overflow-hidden rounded-xs border border-(--hue-line) bg-white">
              <div className="flex items-center justify-between">
                <div className="flex min-w-0 flex-1 items-center gap-2.5 px-4 py-3">
                  <span className="shrink-0 font-mono text-[13px] font-medium text-blue-03">
                    {`0${step + 1}`}
                  </span>
                  <span className="min-w-0 overflow-x-auto whitespace-nowrap font-mono text-[13px] text-stone-900">
                    {STEPS[step].line}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={nextStep}
                  className="inline-flex h-11 w-24 shrink-0 items-center justify-center gap-1.5 border-l border-(--hue-line) px-3 font-mono text-[12px] text-stone-600 hover:bg-(--hue-tint) hover:text-blue-03 transition-colors cursor-pointer"
                >
                  <span>Next</span>
                  <span aria-hidden="true">&rarr;</span>
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column: Isometric Diagram */}
        <div className="relative flex w-full bg-stone-50 p-3">
          <HeroIsometricDrawing />
        </div>
      </div>

      {/* Side gutter right */}
      <div className="hidden h-full bg-stone-50 md:block" />
    </section>
  );
}
