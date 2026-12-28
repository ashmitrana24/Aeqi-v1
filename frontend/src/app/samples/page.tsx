import React from "react";
import { SamplesExplorer } from "@/components/site/SamplesExplorer";
import { Band, ButtonLink, NextStep, PageHero, SitePage, Spacer } from "@/components/site/SiteShell";

export const metadata = {
  title: "Sample contracts — Aeqi",
  description: "Three made-up contracts and exactly what Aeqi finds in each one.",
};

const STEPS = [
  { title: "Pick a contract", text: "Two have problems planted in them. One is clean." },
  { title: "Read it as printed", text: "Try to spot the problems before you look." },
  { title: "Switch to checked", text: "See what Aeqi marks, and why." },
];

export default function SamplesPage() {
  return (
    <SitePage hue="apricot">
      <PageHero
        before="Can you spot"
        highlight="what is wrong?"
        intro="Three made-up contracts, with the results Aeqi gives for each file. Download them and check for yourself."
        actions={<ButtonLink href="#samples">Open a sample</ButtonLink>}
      >
        <ol className="flex flex-col gap-px border border-stone-300 bg-stone-200 shadow-sm">
          {STEPS.map((step, index) => (
            <li key={step.title} className="flex gap-5 bg-white p-5 sm:p-6">
              <span className="flex size-8 shrink-0 items-center justify-center rounded-xs border border-(--hue-line) bg-(--hue-tint) font-mono text-[13px] text-(--hue-ink)">
                {index + 1}
              </span>
              <div>
                <h2 className="text-[17px] text-stone-900">{step.title}</h2>
                <p className="mt-0.5 text-[14.5px] leading-relaxed text-stone-600">{step.text}</p>
              </div>
            </li>
          ))}
        </ol>
      </PageHero>
      <Spacer />
      <Band id="samples" label="Sample contracts">
        <SamplesExplorer />
      </Band>
      <Spacer />
      <NextStep title="Have an invitation? Upload one of these to see the full report.">
        <ButtonLink href="/login">Open the app</ButtonLink>
        <ButtonLink href="/checks" variant="secondary">
          All checks
        </ButtonLink>
      </NextStep>
    </SitePage>
  );
}
