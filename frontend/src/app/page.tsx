import React from "react";
import Link from "next/link";
import { Navbar } from "@/components/landing/Navbar";
import { HeroSection } from "@/components/landing/HeroSection";
// Hidden until there are real customers: import { TrustedBySection } from "@/components/landing/TrustedBySection";
import { ApiShowcaseSection } from "@/components/landing/ApiShowcaseSection";
import { BenchmarkSection } from "@/components/landing/BenchmarkSection";
import { PlatformToolkitSection } from "@/components/landing/PlatformToolkitSection";
// Hidden until there is real customer feedback: import { CustomerStoriesSection } from "@/components/landing/CustomerStoriesSection";
import { SecuritySection } from "@/components/landing/SecuritySection";
import { CtaSection } from "@/components/landing/CtaSection";
import { Footer } from "@/components/landing/Footer";
import { ExternalLinkIcon } from "@/components/landing/Icons";

import { LimitsSection } from "@/components/landing/LimitsSection";

export default function Home() {
  return (
    <div className="min-h-screen bg-stone-200 text-stone-900 selection:bg-blue-100 selection:text-stone-900 flex flex-col font-sans">
      {/* Top Navigation */}
      <Navbar />

      {/* Main Content with top padding to account for fixed navbar */}
      <main className="pt-16 md:pt-20 flex flex-col">
        {/* Operator-1 Announcement Banner */}
        <section
          aria-label="Announcement"
          className="flex w-full gap-px bg-stone-900 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]"
        >
          <div className="hidden h-full bg-stone-900 md:block" />
          <Link
            href="/app"
            className="group flex min-h-11 w-full items-center justify-center gap-2.5 bg-stone-900 px-6 py-2.5 text-stone-50 transition-colors hover:bg-stone-850"
          >
            <span className="font-mono text-[11px] uppercase tracking-wider text-amber-400 font-medium">
              New
            </span>
            <span className="text-[13px] md:text-[14px] text-stone-200">
              Aeqi: Deterministic legal contract integrity and risk verification
            </span>
            <span className="inline-flex items-center gap-1 font-mono text-[11px] uppercase tracking-wider text-stone-400 group-hover:text-stone-200 transition-colors">
              Open app
              <ExternalLinkIcon className="size-2.5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
            </span>
          </Link>
          <div className="hidden h-full bg-stone-900 md:block" />
        </section>

        {/* 1px Architectural Grid Spacer */}
        <div className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr] h-4 md:h-6">
          <div className="hidden h-full bg-stone-50 md:block" />
          <div className="w-full h-full bg-stone-50" />
          <div className="hidden h-full bg-stone-50 md:block" />
        </div>

        {/* SECTION 1: HERO SECTION */}
        <HeroSection />

        {/* 1px Architectural Grid Spacer */}
        <div className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr] h-4 md:h-6">
          <div className="hidden h-full bg-stone-50 md:block" />
          <div className="w-full h-full bg-stone-50" />
          <div className="hidden h-full bg-stone-50 md:block" />
        </div>

        {
        // HIDDEN: bring back when Aeqi has real customers whose logos it may show.
        // {/* TRUSTED BY LEADING AI TEAMS LOGO GRID */}
        // <TrustedBySection />
        //
        // {/* 1px Architectural Grid Spacer */}
        // <div className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr] h-4 md:h-6">
        //   <div className="hidden h-full bg-stone-50 md:block" />
        //   <div className="w-full h-full bg-stone-50" />
        //   <div className="hidden h-full bg-stone-50 md:block" />
        // </div>
        }

        {/* SECTION 2: APIS WORKBENCH SECTION */}
        <ApiShowcaseSection />

        {/* 1px Architectural Grid Spacer */}
        <div className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr] h-6 md:h-10">
          <div className="hidden h-full bg-stone-50 md:block" />
          <div className="w-full h-full bg-stone-50" />
          <div className="hidden h-full bg-stone-50 md:block" />
        </div>

        {/* SECTION 3: BENCHMARK SECTION */}
        <BenchmarkSection />

        {/* 1px Architectural Grid Spacer */}
        <div className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr] h-6 md:h-10">
          <div className="hidden h-full bg-stone-50 md:block" />
          <div className="w-full h-full bg-stone-50" />
          <div className="hidden h-full bg-stone-50 md:block" />
        </div>

        {/* SECTION 4: PLATFORM TOOLKIT SECTION */}
        <PlatformToolkitSection />

        {/* 1px Architectural Grid Spacer */}
        <div className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr] h-6 md:h-10">
          <div className="hidden h-full bg-stone-50 md:block" />
          <div className="w-full h-full bg-stone-50" />
          <div className="hidden h-full bg-stone-50 md:block" />
        </div>

        {
        // HIDDEN: bring back with real customer feedback. The quotes in the component are placeholders.
        // {/* SECTION 5: CUSTOMER STORIES SECTION (DARK MODE) */}
        // <CustomerStoriesSection />
        //
        // {/* 1px Architectural Grid Spacer */}
        // <div className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr] h-6 md:h-10">
        //   <div className="hidden h-full bg-stone-50 md:block" />
        //   <div className="w-full h-full bg-stone-50" />
        //   <div className="hidden h-full bg-stone-50 md:block" />
        // </div>
        }

        {/* SECTION 6: ENTERPRISE SECURITY SECTION */}
        <SecuritySection />

        {/* 1px Architectural Grid Spacer */}
        <div className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr] h-6 md:h-10">
          <div className="hidden h-full bg-stone-50 md:block" />
          <div className="w-full h-full bg-stone-50" />
          <div className="hidden h-full bg-stone-50 md:block" />
        </div>

        {/* SECTION 7: SYSTEM LIMITS & HONESTY NOTICE */}
        <LimitsSection />

        {/* 1px Architectural Grid Spacer */}
        <div className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr] h-6 md:h-10">
          <div className="hidden h-full bg-stone-50 md:block" />
          <div className="w-full h-full bg-stone-50" />
          <div className="hidden h-full bg-stone-50 md:block" />
        </div>

        {/* SECTION 8: FINAL CTA BLUEPRINT SECTION */}
        <CtaSection />

        {/* 1px Architectural Grid Spacer */}
        <div className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr] h-6 md:h-10">
          <div className="hidden h-full bg-stone-50 md:block" />
          <div className="w-full h-full bg-stone-50" />
          <div className="hidden h-full bg-stone-50 md:block" />
        </div>

        {/* SECTION 8: FOOTER */}
        <Footer />
      </main>
    </div>
  );
}
