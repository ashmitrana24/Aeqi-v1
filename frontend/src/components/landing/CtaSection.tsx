"use client";

import React from "react";
import Link from "next/link";
import { ContractScanSheet } from "./ContractScanSheet";
import { ScrollHighlight } from "./ScrollHighlight";

export function CtaSection() {
  return (
    <section className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]">
      {/* Side gutter left */}
      <div className="hidden h-full bg-stone-50 md:block" />

      {/* Blueprint panel. The background is static on purpose: moving blurred
          layers here used to make the whole page stutter while scrolling. */}
      <div className="w-full min-w-0 bg-stone-50 p-3">
        <div
          className="relative overflow-hidden rounded-xs bg-blue-04"
          style={{
            backgroundImage: `
              linear-gradient(to right, rgba(176, 207, 246, 0.1) 1px, transparent 1px),
              linear-gradient(to bottom, rgba(176, 207, 246, 0.1) 1px, transparent 1px),
              radial-gradient(ellipse 70% 90% at 72% 45%, #1252a1 0%, transparent 100%)
            `,
            backgroundSize: "28px 28px, 28px 28px, 100% 100%",
          }}
        >
          {/* Blueprint corner marks, as on the hero drawing */}
          <div className="absolute top-2.5 left-2.5 size-2.5 border-t border-l border-blue-02/70 pointer-events-none" />
          <div className="absolute top-2.5 right-2.5 size-2.5 border-t border-r border-blue-02/70 pointer-events-none" />
          <div className="absolute bottom-2.5 left-2.5 size-2.5 border-b border-l border-blue-02/70 pointer-events-none" />
          <div className="absolute right-2.5 bottom-2.5 size-2.5 border-r border-b border-blue-02/70 pointer-events-none" />

          <div className="grid items-center gap-12 px-5 py-14 sm:px-10 sm:py-16 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] lg:gap-12 lg:px-14 lg:py-20">
            <div className="flex flex-col items-start gap-6 lg:gap-7">
              <h2 className="font-sans text-[34px] sm:text-[46px] lg:text-[44px] xl:text-[54px] font-normal leading-[1.12] tracking-[-0.03em] text-white">
                Check a contract
                <br />
                <ScrollHighlight
                  className="-ml-2.5 mt-1 text-white!"
                  bgClassName="bg-white/10"
                  borderClassName="border border-blue-02/50"
                >
                  before you sign it
                </ScrollHighlight>
              </h2>

              <p className="max-w-md text-base font-light leading-relaxed tracking-[-0.01em] text-blue-01 md:text-lg">
                Upload a PDF or Word file. Aeqi marks what does not add up and shows you where. The decision stays
                yours.
              </p>

              <div className="flex w-full flex-col gap-3 sm:w-auto sm:flex-row md:gap-4">
                <Link
                  href="/login"
                  className="flex h-12 w-full items-center justify-center rounded-md border-x border-t border-b-2 border-stone-950 bg-stone-50 px-5 font-mono text-[13px] uppercase tracking-[0.84px] text-stone-900 shadow-xs transition-all hover:bg-white active:translate-y-[1px] active:border-b focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white sm:w-auto sm:min-w-[170px]"
                >
                  Get started
                </Link>
                <Link
                  href="#how-it-works"
                  className="flex h-12 w-full items-center justify-center rounded-md border-x border-t border-b-2 border-blue-02/60 px-5 font-mono text-[13px] uppercase tracking-[0.84px] text-white transition-all hover:bg-white/10 active:translate-y-[1px] active:border-b focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white sm:w-auto sm:min-w-[170px]"
                >
                  How it works
                </Link>
              </div>
            </div>

            <ContractScanSheet />
          </div>
        </div>
      </div>

      {/* Side gutter right */}
      <div className="hidden h-full bg-stone-50 md:block" />
    </section>
  );
}
