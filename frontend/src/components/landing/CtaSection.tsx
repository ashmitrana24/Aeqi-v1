"use client";

import React from "react";
import { CornerDots } from "./Icons";
import { ScrollHighlight } from "./ScrollHighlight";
import { AnimatedGradientBackground } from "./AnimatedGradientBackground";

export function CtaSection() {
  return (
    <section className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]">
      {/* Side gutter left */}
      <div className="hidden h-full bg-stone-50 md:block" />

      {/* Main Content Area with Architectural Grid Background */}
      <div
        className="relative flex w-full flex-col p-4 sm:p-8 md:p-12 lg:p-16"
        style={{
          backgroundColor: "#f7f7f6",
          backgroundImage: `
            linear-gradient(to right, rgba(120, 113, 108, 0.07) 1px, transparent 1px),
            linear-gradient(to bottom, rgba(120, 113, 108, 0.07) 1px, transparent 1px)
          `,
          backgroundSize: "24px 24px",
        }}
      >
        {/* Dashed outer blueprint bounding box matching the reference screenshot */}
        <div className="relative w-full rounded-xs border border-dashed border-stone-400 sm:border-stone-500/70 p-4 sm:p-6 md:p-10 lg:p-12 bg-transparent">
          <CornerDots dotClassName="bg-stone-400 sm:bg-stone-500/70" />

          {/* Blueprint Sheet Container with Code-Based Gradient Background */}
          <div className="relative flex min-h-[400px] sm:min-h-[460px] md:min-h-[500px] w-full flex-col items-center justify-center overflow-hidden rounded-xs border border-stone-300/80 p-8 sm:p-14 text-center shadow-sm">
            {/* Pure Code Animated Gradient Mesh Background */}
            <AnimatedGradientBackground />

            {/* Skeuomorphic Curled Dog-Eared Fold in Top-Left Corner (Reference Screenshot) */}
            <div className="absolute top-0 left-0 size-14 sm:size-16 z-20 pointer-events-none">
              <svg viewBox="0 0 64 64" fill="none" className="size-full overflow-visible">
                <defs>
                  <filter id="curl-shadow" x="-30%" y="-30%" width="180%" height="180%">
                    <feDropShadow dx="3" dy="4" stdDeviation="4" floodColor="#0f2b5c" floodOpacity="0.22" />
                  </filter>
                  <linearGradient id="flap-grad" x1="0" y1="0" x2="1" y2="1">
                    <stop offset="0%" stopColor="#ffffff" />
                    <stop offset="45%" stopColor="#f0f0f0" />
                    <stop offset="100%" stopColor="#dcdcdc" />
                  </linearGradient>
                </defs>
                {/* Background cutout showing the surface beneath the curled sheet */}
                <path d="M0 0 H56 C38 4, 18 20, 0 56 Z" fill="#f7f7f6" />
                {/* Under-fold shadow crease */}
                <path d="M56 0 C38 6, 18 22, 0 56" stroke="#a8a29e" strokeWidth="0.8" />
                {/* Curled organic paper flap */}
                <path
                  d="M56 0 C42 32, 32 42, 0 56 C26 53, 53 26, 56 0 Z"
                  fill="url(#flap-grad)"
                  filter="url(#curl-shadow)"
                />
              </svg>
            </div>

            {/* Architectural Binder Punch Holes on Right Edge (Reference Screenshot) */}
            <div className="absolute top-0 right-4 sm:right-6 md:right-8 h-full flex flex-col justify-between py-10 sm:py-12 pointer-events-none z-10">
              {/* Top circle hole */}
              <div className="size-5 sm:size-6 rounded-full bg-[#f7f7f6] border border-blue-200/90 shadow-[inset_0_1px_2.5px_rgba(0,0,0,0.18)]" />
              {/* Elongated punch slot 1 */}
              <div className="w-5 sm:w-6 h-16 sm:h-20 rounded-full bg-[#f7f7f6] border border-blue-200/90 shadow-[inset_0_1px_2.5px_rgba(0,0,0,0.18)]" />
              {/* Elongated punch slot 2 */}
              <div className="w-5 sm:w-6 h-16 sm:h-20 rounded-full bg-[#f7f7f6] border border-blue-200/90 shadow-[inset_0_1px_2.5px_rgba(0,0,0,0.18)]" />
              {/* Bottom circle hole */}
              <div className="size-5 sm:size-6 rounded-full bg-[#f7f7f6] border border-blue-200/90 shadow-[inset_0_1px_2.5px_rgba(0,0,0,0.18)]" />
            </div>


            {/* Main Headline & Floating Action Dock */}
            <div className="relative z-10 flex flex-col items-center gap-7 sm:gap-9 max-w-3xl px-4 py-4">
              <h2 className="font-sans text-[34px] sm:text-[46px] md:text-[56px] font-normal leading-[1.12] tracking-[-0.03em] text-stone-900">
                Turn your documents into
                <br />
                <ScrollHighlight
                  bgClassName="bg-white/60 backdrop-blur-xs"
                  borderClassName="border border-white/80 shadow-2xs"
                  className="mt-1"
                >
                  high quality data
                </ScrollHighlight>
              </h2>

              {/* Centered Floating White Action Dock with Corner Screw Dots (Reference Screenshot) */}
              <div className="relative flex flex-col sm:flex-row items-center gap-3 rounded-xs border border-stone-200/90 bg-[#fafaf9] px-4 py-3 sm:px-5 sm:py-3.5 shadow-[0_4px_24px_rgba(15,40,90,0.08)]">
                {/* 4 Corner screw dots */}
                <div aria-hidden="true" className="size-1 rounded-full bg-stone-300 border border-stone-400/50 absolute top-1.5 left-1.5" />
                <div aria-hidden="true" className="size-1 rounded-full bg-stone-300 border border-stone-400/50 absolute top-1.5 right-1.5" />
                <div aria-hidden="true" className="size-1 rounded-full bg-stone-300 border border-stone-400/50 absolute bottom-1.5 left-1.5" />
                <div aria-hidden="true" className="size-1 rounded-full bg-stone-300 border border-stone-400/50 absolute bottom-1.5 right-1.5" />

                {/* Primary Button: TRY FOR FREE */}
                <a
                  href="#get-started"
                  className="flex h-11 w-full sm:w-44 items-center justify-center rounded-xs bg-[#1c1917] px-6 font-mono text-[11.5px] uppercase tracking-[0.14em] font-medium text-stone-50 border-x border-t border-stone-950 border-b-2 border-b-black shadow-xs transition-all hover:bg-stone-800 active:translate-y-[1px] active:border-b"
                >
                  Try for free
                </a>

                {/* Secondary Button: BOOK DEMO */}
                <a
                  href="#book-demo"
                  className="flex h-11 w-full sm:w-44 items-center justify-center rounded-xs bg-[#fafaf9] px-6 font-mono text-[11.5px] uppercase tracking-[0.14em] font-medium text-stone-800 border border-stone-300 border-b-2 border-b-stone-400 shadow-xs transition-all hover:bg-stone-100 hover:border-stone-400 active:translate-y-[1px] active:border-b"
                >
                  Book demo
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Side gutter right */}
      <div className="hidden h-full bg-stone-50 md:block" />
    </section>
  );
}
