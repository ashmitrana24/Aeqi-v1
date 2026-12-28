import React from "react";
import { WordingPairs } from "@/components/site/WordingPairs";
import { Band, ButtonLink, NextStep, PageHero, Panel, SectionTitle, SitePage, Spacer } from "@/components/site/SiteShell";
import { DISCLAIMERS } from "@/lib/constants/disclaimers";

export const metadata = {
  title: "About — Aeqi",
  description: "What Aeqi is, how it works and what it will not claim.",
};

const PRINCIPLES = [
  {
    title: "Show the evidence",
    text: "Every finding shows what was found and where, so you can check it yourself.",
  },
  {
    title: "Same file, same score",
    text: "Fixed rules work out the scores. No chatbot decides them, so they do not change from one run to the next.",
  },
  {
    title: "Say what was not checked",
    text: "If a page is a scan, or a check did not finish, the report tells you.",
  },
  {
    title: "Publish the weak results",
    text: "Our benchmarks show what Aeqi misses, next to what it finds.",
  },
];

const MILESTONES = [
  { date: "October 2026", title: "The checks", text: "Hidden text, later edits, broken signatures and contradictions." },
  { date: "November 2026", title: "Comparing versions", text: "Two versions of a contract, clause by clause." },
  { date: "December 2026", title: "Clause risk and reports", text: "A second score for risky terms, a PDF report and Word files." },
  { date: "28 December 2026", title: "Open by invitation", text: "The first invited people can use the app." },
];

export default function AboutPage() {
  return (
    <SitePage hue="apricot">
      <PageHero
        before="A second pair of eyes"
        highlight="on your contract"
        intro="Aeqi reads a contract before you sign it. It looks for signs that the file was changed, for places where the contract contradicts itself, and for terms that deserve a closer look."
        actions={
          <>
            <ButtonLink href="/samples">See it work</ButtonLink>
            <ButtonLink href="/checks" variant="secondary">
              What it checks
            </ButtonLink>
          </>
        }
      >
        <WordingPairs />
      </PageHero>
      <Spacer />
      <Band label="How we work">
        <SectionTitle title="Four rules we build by" />
        <div className="grid gap-px bg-stone-200 sm:grid-cols-2">
          {PRINCIPLES.map((item) => (
            <Panel key={item.title} className="flex flex-col gap-2 transition-colors duration-300 hover:bg-(--hue-wash)">
              <h3 className="text-[19px] font-medium tracking-[-0.01em] text-stone-900">{item.title}</h3>
              <p className="max-w-md text-[15px] font-light leading-relaxed text-stone-600">{item.text}</p>
            </Panel>
          ))}
        </div>
      </Band>
      <Spacer />
      <Band label="Progress">
        <SectionTitle title="Where the project is">
          Aeqi is a student project. The first code was written on 2 October 2026.
        </SectionTitle>
        <ol className="grid gap-px bg-stone-200 sm:grid-cols-2 lg:grid-cols-4">
          {MILESTONES.map((item, index) => {
            const current = index === MILESTONES.length - 1;
            return (
              <li key={item.title} className="relative flex flex-col gap-2 bg-stone-50 p-6 pt-8 md:p-8 lg:p-10 lg:pr-6">
                <span aria-hidden="true" className={`absolute inset-x-0 top-0 h-[3px] ${current ? "bg-apricot-03" : "bg-(--hue-line)"}`} />
                <p className="text-[13.5px] text-stone-500">{item.date}</p>
                <h3 className="text-[17px] font-medium text-stone-900">{item.title}</h3>
                <p className="text-[14.5px] font-light leading-relaxed text-stone-600">{item.text}</p>
              </li>
            );
          })}
        </ol>
        <Panel tone="bg-(--hue-wash)" className="py-6! lg:py-7!">
          <p className="max-w-3xl text-[14px] leading-relaxed text-stone-600">{DISCLAIMERS.STUDENT_PROJECT}</p>
        </Panel>
      </Band>
      <Spacer />
      <NextStep title="Read how well it works, and where it does not.">
        <ButtonLink href="/benchmarks">Benchmarks</ButtonLink>
        <ButtonLink href="/docs" variant="secondary">
          Read the docs
        </ButtonLink>
      </NextStep>
    </SitePage>
  );
}
