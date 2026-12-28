import React from "react";
import { ChecksExplorer } from "@/components/site/ChecksExplorer";
import { Band, ButtonLink, NextStep, PageHero, SitePage, Spacer } from "@/components/site/SiteShell";
import { CHECK_COUNT, CHECK_GROUPS } from "@/lib/constants/checks";

export const metadata = {
  title: "Checks — Aeqi",
  description: "Every check Aeqi runs on a contract, what it means and what to do about it.",
};

export default function ChecksPage() {
  return (
    <SitePage>
      <PageHero
        before={`${CHECK_COUNT} checks`}
        highlight="explained one by one"
        intro="Each check looks for one kind of problem and gives the same answer every time. Some need a PDF and some need a Word file. Pick one to see an example and what to do about it."
        actions={
          <>
            <ButtonLink href="#explore">Explore the checks</ButtonLink>
            <ButtonLink href="/benchmarks" variant="secondary">
              How well they work
            </ButtonLink>
          </>
        }
      >
        <dl className="flex flex-col gap-px border border-stone-300 bg-stone-200 shadow-sm">
          {CHECK_GROUPS.map((group) => (
            <div key={group.id} className="flex items-start justify-between gap-6 bg-white p-5 sm:p-6">
              <div>
                <dt className="text-[18px] tracking-[-0.01em] text-stone-900">{group.name}</dt>
                <dd className="mt-1 text-[14px] leading-relaxed text-stone-600">{group.summary}</dd>
              </div>
              <dd className="shrink-0 pt-1 text-right text-[13px] text-stone-500">{group.score}</dd>
            </div>
          ))}
        </dl>
      </PageHero>
      <Spacer />
      <Band id="explore" label="All checks">
        <ChecksExplorer />
      </Band>
      <Spacer />
      <NextStep title="See them find real problems in a sample file.">
        <ButtonLink href="/samples">Sample contracts</ButtonLink>
        <ButtonLink href="/docs" variant="secondary">
          Read the docs
        </ButtonLink>
      </NextStep>
    </SitePage>
  );
}
