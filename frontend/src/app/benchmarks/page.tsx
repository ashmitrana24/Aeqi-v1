import React from "react";
import { BenchmarkSection } from "@/components/landing/BenchmarkSection";
import { MoreResults } from "@/components/site/MoreResults";
import { Band, ButtonLink, NextStep, PageHero, REPO_URL, SectionTitle, SitePage, Spacer } from "@/components/site/SiteShell";
import { BENCHMARK_VIEWS } from "@/lib/constants/benchmarks";

export const metadata = {
  title: "Benchmarks — Aeqi",
  description: "What Aeqi finds, what it misses and how often it is wrong, measured on public contracts.",
};

const QUESTIONS = [
  { question: "Changes we planted ourselves", answer: `${BENCHMARK_VIEWS[0].headline} found.` },
  { question: "Real contracts altered with other tools", answer: `${BENCHMARK_VIEWS[1].headline} caught.` },
  { question: "Public contracts we did not alter", answer: `${BENCHMARK_VIEWS[2].headline} flagged for review.` },
];

export default function BenchmarksPage() {
  return (
    <SitePage>
      <PageHero
        before="What it finds,"
        highlight="and what it misses"
        intro="Every figure here comes from a saved results file. An automatic test fails if this page and the files disagree."
        actions={
          <>
            <ButtonLink href="#benchmarks">See the results</ButtonLink>
            <ButtonLink href={`${REPO_URL}/blob/main/docs/evaluation.md`} variant="secondary">
              Read the method
            </ButtonLink>
          </>
        }
      >
        <dl className="flex flex-col gap-px border border-stone-300 bg-stone-200 shadow-sm">
          {QUESTIONS.map((item) => (
            <div key={item.question} className="bg-white p-5 sm:p-6">
              <dt className="text-[13.5px] text-stone-500">{item.question}</dt>
              <dd className="mt-1 text-[19px] leading-snug tracking-[-0.01em] tabular-nums text-stone-900">{item.answer}</dd>
            </div>
          ))}
        </dl>
      </PageHero>
      <Spacer />
      <BenchmarkSection />
      <Spacer />
      <Band label="More results">
        <SectionTitle title="Terms, comparisons and labels">
          The checks above look for altered files and contradictions. These three measure the rest of Aeqi.
        </SectionTitle>
        <MoreResults />
      </Band>
      <Spacer />
      <NextStep title="Test it yourself on a contract with known problems.">
        <ButtonLink href="/samples">Sample contracts</ButtonLink>
        <ButtonLink href="/checks" variant="secondary">
          All checks
        </ButtonLink>
      </NextStep>
    </SitePage>
  );
}
