import React from "react";
import { GithubIcon } from "@/components/landing/Icons";
import { CopyBlock } from "@/components/site/CopyBlock";
import { SourceExplorer } from "@/components/site/SourceExplorer";
import { Band, ButtonLink, NextStep, PageHero, Panel, REPO_URL, SectionTitle, SitePage, Spacer } from "@/components/site/SiteShell";

export const metadata = {
  title: "Open source — Aeqi",
  description: "Read the code behind Aeqi, and run it on your own computer.",
};

const FACTS = [
  {
    title: "You can read all of it",
    text: "The checks, the scoring rules, the tests and the evaluation results are public.",
  },
  {
    title: "It is open source",
    text: "The licence is AGPL-3.0. You may use, change and share the code. If you offer a changed version to others, share its code too.",
  },
  {
    title: "Found a mistake?",
    text: "Open an issue on GitHub. Never attach a real contract, because issues are public.",
  },
];

export default function SourcePage() {
  return (
    <SitePage>
      <PageHero
        before="Don’t take our word,"
        highlight="read the code"
        intro="Everything Aeqi does to a contract is in a public repository. You can also run the whole app on your own computer."
        actions={
          <>
            <ButtonLink href={REPO_URL}>
              <GithubIcon className="size-4" />
              View on GitHub
            </ButtonLink>
            <ButtonLink href={`${REPO_URL}#quick-start`} variant="secondary">
              Full setup guide
            </ButtonLink>
          </>
        }
      >
        <CopyBlock
          title="Run it with Docker"
          lines={[
            "git clone https://github.com/ashmitrana24/Aeqi-v1.git",
            "cd Aeqi-v1",
            "cp backend/.env.example .env",
            "# open .env and set the values in the setup guide",
            "docker compose up --build",
          ]}
        />
        <p className="mt-4 text-[14px] leading-relaxed text-stone-600">
          Then open localhost:3000 on the same computer and sign up.
        </p>
      </PageHero>
      <Spacer />
      <Band label="Folders">
        <SectionTitle title="Where to find things" />
        <SourceExplorer />
      </Band>
      <Spacer />
      <Band label="Using the code">
        <div className="grid gap-px bg-stone-200 md:grid-cols-3">
          {FACTS.map((fact) => (
            <Panel key={fact.title} className="flex flex-col gap-2">
              <h2 className="text-[18px] font-medium tracking-[-0.01em] text-stone-900">{fact.title}</h2>
              <p className="text-[14.5px] font-light leading-relaxed text-stone-600">{fact.text}</p>
            </Panel>
          ))}
        </div>
      </Band>
      <Spacer />
      <NextStep title="Learn how to read a report.">
        <ButtonLink href="/docs">Read the docs</ButtonLink>
        <ButtonLink href={`${REPO_URL}/issues`} variant="secondary">
          Open an issue
        </ButtonLink>
      </NextStep>
    </SitePage>
  );
}
