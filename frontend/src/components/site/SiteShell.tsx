import React from "react";
import Link from "next/link";
import { Navbar } from "@/components/landing/Navbar";
import { Footer } from "@/components/landing/Footer";
import { CornerDots } from "@/components/landing/Icons";
import { ScrollHighlight } from "@/components/landing/ScrollHighlight";

const COLUMNS =
  "flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]";

export const FOCUS = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-03";

/** One full-width row of the site grid: gutter, content, gutter. */
export function Band({ children, id, label }: { children: React.ReactNode; id?: string; label?: string }) {
  return (
    <section id={id} aria-label={label} className={`${COLUMNS} scroll-mt-20`}>
      <div className="hidden h-full bg-stone-50 md:block" />
      <div className="flex w-full min-w-0 flex-col gap-px bg-stone-200">{children}</div>
      <div className="hidden h-full bg-stone-50 md:block" />
    </section>
  );
}

export function Spacer() {
  return (
    <div aria-hidden="true" className={`${COLUMNS} h-6 md:h-10`}>
      <div className="hidden h-full bg-stone-50 md:block" />
      <div className="h-full w-full bg-stone-50" />
      <div className="hidden h-full bg-stone-50 md:block" />
    </div>
  );
}

/** A cell of the grid with the corner marks used across the site. */
export function Panel({
  children,
  className = "",
  tone = "bg-stone-50",
  id,
}: {
  children: React.ReactNode;
  id?: string;
  className?: string;
  tone?: string;
}) {
  return (
    <div id={id} className={`relative min-w-0 ${tone} p-6 md:p-8 lg:p-10 ${className}`}>
      <CornerDots />
      {children}
    </div>
  );
}

const HUES = { sky: "hue-sky", sage: "hue-sage", apricot: "hue-apricot" };

/** Page frame for every page behind the navigation bar, with its one tint. */
export function SitePage({ children, hue = "sky" }: { children: React.ReactNode; hue?: keyof typeof HUES }) {
  return (
    <div className={`${HUES[hue]} flex min-h-screen flex-col bg-stone-200 font-sans text-stone-900 selection:bg-blue-100 selection:text-stone-900`}>
      <Navbar />
      <main className="flex flex-1 flex-col pt-16 md:pt-20">
        <Spacer />
        {children}
        <Spacer />
      </main>
      <Footer />
    </div>
  );
}

/** Page title on the left, something to use or read on the right. */
export function PageHero({
  before,
  highlight,
  after,
  intro,
  actions,
  children,
}: {
  before?: string;
  highlight: string;
  after?: string;
  intro: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <Band>
      <div className="grid grid-cols-1 gap-px lg:grid-cols-2">
        <div className="flex min-w-0 flex-col gap-px">
          <div className="relative flex flex-1 flex-col justify-center gap-6 bg-stone-50 px-6 py-12 md:px-8 lg:px-10 lg:py-20">
            <CornerDots />
            <h1 className="font-sans text-[34px] font-normal leading-[1.12] tracking-[-0.03em] text-stone-900 sm:text-[44px] lg:text-[48px]">
              {before && (
                <>
                  {before}
                  <br />
                </>
              )}
              <ScrollHighlight className="-ml-2.5" delay={0.15}>
                {highlight}
              </ScrollHighlight>
              {after && (
                <>
                  <br />
                  {after}
                </>
              )}
            </h1>
            <p className="max-w-xl text-base font-light leading-relaxed tracking-[-0.01em] text-stone-600 md:text-lg">
              {intro}
            </p>
          </div>
          {actions && (
            <div className="relative flex flex-col gap-3 bg-(--hue-wash) px-6 py-5 sm:flex-row md:gap-4 md:px-8 lg:px-10">
              <CornerDots />
              {actions}
            </div>
          )}
        </div>
        <div className="relative flex min-w-0 flex-col justify-center bg-(--hue-tint) p-6 md:p-8 lg:p-10">
          <div className="pointer-events-none absolute inset-0 bg-grid-stone" />
          <CornerDots />
          <div className="relative z-10">{children}</div>
        </div>
      </div>
    </Band>
  );
}

export function SectionTitle({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <Panel tone="bg-(--hue-wash)" className="flex flex-col gap-3">
      <h2 className="max-w-3xl font-sans text-[26px] font-normal leading-[1.15] tracking-[-0.025em] text-stone-900 sm:text-[32px]">
        {title}
      </h2>
      {children && (
        <p className="max-w-2xl text-[15px] font-light leading-relaxed text-stone-600 md:text-[16px]">{children}</p>
      )}
    </Panel>
  );
}

/** The pressable mono button used across the site, as a link. */
export function ButtonLink({
  href,
  children,
  variant = "primary",
  download,
}: {
  href: string;
  children: React.ReactNode;
  variant?: "primary" | "secondary";
  download?: boolean;
}) {
  const look =
    variant === "primary"
      ? "border-stone-950 bg-stone-900 text-stone-50 hover:border-blue-04 hover:bg-blue-03 hover:text-white"
      : "border-stone-600 bg-stone-50 text-stone-800 hover:border-blue-03 hover:bg-white hover:text-blue-03";
  const className = `inline-flex h-12 w-full items-center justify-center gap-2 rounded-md border-x border-t border-b-2 px-5 font-mono text-[13px] uppercase tracking-[0.84px] shadow-xs transition-all active:translate-y-[1px] active:border-b sm:w-auto sm:min-w-[170px] ${FOCUS} ${look}`;
  if (download) {
    return (
      <a href={href} download className={className}>
        {children}
      </a>
    );
  }
  if (href.startsWith("mailto:")) {
    return (
      <a href={href} className={className}>
        {children}
      </a>
    );
  }
  return (
    <Link href={href} className={className}>
      {children}
    </Link>
  );
}

/** Closing row of a page: one sentence and where to go next. */
export function NextStep({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Band>
      <Panel tone="bg-(--hue-wash)" className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
        <h2 className="max-w-xl font-sans text-[24px] font-normal leading-[1.2] tracking-[-0.02em] text-stone-900 sm:text-[28px]">
          {title}
        </h2>
        <div className="flex flex-col gap-3 sm:flex-row md:gap-4">{children}</div>
      </Panel>
    </Band>
  );
}
