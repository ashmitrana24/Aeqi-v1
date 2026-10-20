"use client";

import React, { useState } from "react";
import Link from "next/link";
import { CornerDots, ExternalLinkIcon, CopyIcon, CheckIcon } from "./Icons";
import { HeroIsometricDrawing } from "./HeroIsometricDrawing";
import { ScrollHighlight } from "./ScrollHighlight";

const INSTALL_COMMANDS: Record<string, string> = {
  Python: "pip install aeqi-ai",
  TypeScript: "npm install @aeqi/sdk",
  Java: "implementation 'ai.aeqi:sdk:1.0.0'",
  Go: "go get github.com/aeqi/sdk-go",
  CLI: "brew install aeqi/tap/aeqi",
};

export function HeroSection() {
  const [activeTab, setActiveTab] = useState<string>("Python");
  const [copied, setCopied] = useState<boolean>(false);

  const copyCommand = () => {
    const cmd = INSTALL_COMMANDS[activeTab];
    if (cmd) {
      navigator.clipboard.writeText(cmd);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <section className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]">
      {/* Side gutter left */}
      <div className="hidden h-full bg-stone-50 md:block" />

      {/* Main hero grid */}
      <div className="grid grid-cols-1 gap-px lg:grid-cols-2 w-full bg-stone-200">
        {/* Left Column: Heading, CTA buttons, SDK install */}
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
          <div className="relative flex w-full flex-col sm:flex-row items-center gap-3 bg-stone-100 px-6 py-5 md:gap-4 md:px-10">
            <CornerDots />
            <Link
              href="/login"
              className="flex h-12 w-full sm:w-auto sm:min-w-[170px] items-center justify-center rounded-md border-x border-t border-b-2 border-stone-950 bg-stone-900 px-5 font-mono text-[13px] uppercase tracking-[0.84px] text-stone-50 shadow-xs transition-all hover:bg-stone-800 hover:text-stone-200 active:translate-y-[1px] active:border-b"
            >
              Try for free
            </Link>
            <Link
              href="#demo"
              className="flex h-12 w-full sm:w-auto sm:min-w-[170px] items-center justify-center rounded-md border-x border-t border-b-2 border-stone-600 bg-stone-50 px-5 font-mono text-[13px] uppercase tracking-[0.84px] text-stone-800 shadow-xs transition-all hover:bg-stone-100 hover:text-stone-700 active:translate-y-[1px] active:border-b"
            >
              Book demo
            </Link>
          </div>

          {/* Code install row with tabs */}
          <div className="relative hidden w-full flex-col gap-3.5 bg-stone-100 px-6 py-5 md:flex md:px-10 md:py-6">
            <CornerDots />
            <div className="flex items-center justify-between">
              <div
                className="flex items-center gap-5 font-mono text-[12px]"
                role="tablist"
              >
                {(["Python", "TypeScript", "Java", "Go", "CLI"] as const).map(
                  (tab) => {
                    const isActive = activeTab === tab;
                    return (
                      <button
                        key={tab}
                        type="button"
                        role="tab"
                        aria-selected={isActive}
                        onClick={() => setActiveTab(tab)}
                        className={`relative pb-1 text-left transition-colors cursor-pointer ${
                          isActive
                            ? "text-stone-900 font-medium"
                            : "text-stone-400 hover:text-stone-700"
                        }`}
                      >
                        {tab}
                        {isActive && (
                          <span className="absolute right-0 bottom-0 left-0 h-[1.5px] bg-stone-900" />
                        )}
                      </button>
                    );
                  }
                )}
              </div>

              <a
                href="#limits"
                className="inline-flex items-center gap-1.5 font-mono text-[12px] text-stone-600 hover:text-stone-950 transition-colors"
              >
                View limits
                <ExternalLinkIcon className="size-2.5" />
              </a>
            </div>

            {/* Terminal Command Box */}
            <div className="overflow-hidden rounded-xs border border-stone-200 bg-stone-50">
              <div className="flex items-center justify-between">
                <div className="flex min-w-0 flex-1 items-center gap-2.5 px-4 py-3">
                  <span className="shrink-0 font-mono text-[13px] font-medium text-blue-600">
                    $
                  </span>
                  <code className="min-w-0 overflow-x-auto whitespace-nowrap font-mono text-[13px] text-stone-900">
                    {INSTALL_COMMANDS[activeTab]}
                  </code>
                </div>
                <button
                  type="button"
                  onClick={copyCommand}
                  className="inline-flex h-11 w-24 shrink-0 items-center justify-center gap-1.5 border-l border-stone-200 px-3 font-mono text-[12px] text-stone-600 hover:bg-stone-100 hover:text-stone-950 transition-colors cursor-pointer"
                >
                  {copied ? (
                    <>
                      <CheckIcon className="size-3.5 text-emerald-600" />
                      <span className="text-emerald-700 font-medium">Copied</span>
                    </>
                  ) : (
                    <>
                      <CopyIcon className="size-3.5" />
                      <span>Copy</span>
                    </>
                  )}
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
