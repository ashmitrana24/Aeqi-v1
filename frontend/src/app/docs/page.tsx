import React from "react";
import Link from "next/link";
import { DocsNav } from "@/components/site/DocsNav";
import { ScoreScale } from "@/components/site/ScoreScale";
import { Band, ButtonLink, FOCUS, NextStep, PageHero, Panel, REPO_URL, SitePage, Spacer } from "@/components/site/SiteShell";
import { SCORE_BANDS } from "@/lib/constants/score-bands";

export const metadata = {
  title: "Docs — Aeqi",
  description: "How to upload a contract, read the report and understand the two scores.",
};

function A({ href, children }: { href: string; children: React.ReactNode }) {
  const className = `text-blue-03 underline underline-offset-4 hover:text-blue-04 ${FOCUS}`;
  return href.startsWith("http") ? (
    <a href={href} target="_blank" rel="noopener noreferrer" className={className}>
      {children}
    </a>
  ) : (
    <Link href={href} className={className}>
      {children}
    </Link>
  );
}

function List({ items }: { items: React.ReactNode[] }) {
  return (
    <ul className="flex flex-col gap-2.5">
      {items.map((item, index) => (
        <li key={index} className="relative pl-6">
          <span aria-hidden="true" className="absolute top-[11px] left-0 size-1.5 bg-blue-03" />
          {item}
        </li>
      ))}
    </ul>
  );
}

const { integrity, clauseRisk } = SCORE_BANDS;

const SECTIONS: { id: string; title: string; body: React.ReactNode }[] = [
  {
    id: "start",
    title: "Get started",
    body: (
      <>
        <p>You need an invitation to use the app. Without one, you can still open the <A href="/samples">sample contracts</A>.</p>
        <List
          items={[
            "Open the link you were sent, or choose “Get started” and enter your code.",
            "Create an account and confirm your email address.",
            "Upload a contract, or pick a sample in the app.",
          ]}
        />
      </>
    ),
  },
  {
    id: "upload",
    title: "Upload a contract",
    body: (
      <>
        <p>Drop in a PDF or a Word file. The results open when the checks finish.</p>
        <List
          items={[
            "PDF or .docx, up to 25 MB. Save an old .doc file as .docx first.",
            "English contracts only.",
            "Remove the password first. Locked PDFs are rejected.",
            "Scanned pages cannot be read yet. Aeqi tells you when a page is a scan.",
          ]}
        />
      </>
    ),
  },
  {
    id: "scores",
    title: "The two scores",
    body: (
      <>
        <p>Both scores go from 0 to 100. Higher means there is more to check. They are never added together.</p>
        <List
          items={[
            <><strong className="font-medium text-stone-900">Integrity score.</strong> Was the file changed, and does the contract contradict itself? Medium from {integrity.medium}, high from {integrity.high}. {integrity.exception}</>,
            <><strong className="font-medium text-stone-900">Clause risk score.</strong> How many terms usually need a closer look? Medium from {clauseRisk.medium}, high from {clauseRisk.high}.</>,
          ]}
        />
        <p>A low score is not a promise. It means the checks did not find a problem.</p>
      </>
    ),
  },
  {
    id: "findings",
    title: "Findings",
    body: (
      <>
        <p>A finding is one thing to look at. It shows the text, the place on the page and what to check next.</p>
        <List
          items={[
            "Start with critical and high. Low findings are minor notes.",
            "“Uncertain” means that Aeqi is not sure. Low and uncertain findings do not raise the score.",
            "Mark each one as confirmed or dismissed to keep track.",
          ]}
        />
        <p>The <A href="/checks">checks page</A> explains every kind of finding.</p>
      </>
    ),
  },
  {
    id: "clause-risk",
    title: "Clause risk",
    body: (
      <>
        <p>This lists terms that people often want to discuss before they sign, such as automatic renewal or no liability limit.</p>
        <p>A term marked “possible” comes from a rule that is not reliable enough yet. It does not change the score.</p>
      </>
    ),
  },
  {
    id: "key-terms",
    title: "Key terms",
    body: (
      <p>
        Governing law, notice periods, renewal, liability limit and payment time in one place. “Not found” means that Aeqi
        did not find the term. It may still be in the contract.
      </p>
    ),
  },
  {
    id: "compare",
    title: "Compare versions",
    body: (
      <p>
        Open a contract, choose “Compare versions” and pick the other version. Aeqi lines up the clauses and shows what was
        added, removed or changed.
      </p>
    ),
  },
  {
    id: "report",
    title: "PDF report",
    body: (
      <p>
        Choose “Download report” to save the result. The report explains each finding in plain English and lists what was
        not checked.
      </p>
    ),
  },
  {
    id: "your-data",
    title: "Your data",
    body: (
      <>
        <p>Only your account can open the contracts you upload. You can delete one, all of them, or your whole account in the settings.</p>
        <p>The checks run on our server, without a chatbot. The <A href="/privacy">privacy policy</A> has the details.</p>
      </>
    ),
  },
  {
    id: "self-host",
    title: "Run it yourself",
    body: (
      <p>
        You can run the whole app on your own computer with Docker. Follow the <A href={`${REPO_URL}#quick-start`}>setup guide</A> on GitHub.
      </p>
    ),
  },
];

export default function DocsPage() {
  return (
    <SitePage>
      <PageHero
        before="From upload"
        highlight="to understanding"
        intro="How to check a contract and read what comes back. Drag the slider to see what a score means."
        actions={
          <>
            <ButtonLink href="#start">Start here</ButtonLink>
            <ButtonLink href="/samples" variant="secondary">
              See a sample
            </ButtonLink>
          </>
        }
      >
        <ScoreScale />
      </PageHero>
      <Spacer />
      <Band label="Guide">
        <div className="grid grid-cols-1 gap-px bg-stone-200 lg:grid-cols-[300px_minmax(0,1fr)]">
          <Panel tone="bg-stone-100">
            <DocsNav sections={SECTIONS.map(({ id, title }) => ({ id, title }))} />
          </Panel>
          <div className="flex min-w-0 flex-col gap-px bg-stone-200">
            {SECTIONS.map((section) => (
              <section key={section.id} id={section.id} className="grid scroll-mt-20 gap-4 bg-stone-50 px-6 py-9 md:grid-cols-[210px_minmax(0,1fr)] md:gap-8 md:px-8 lg:px-10 lg:py-11">
                <h2 className="text-[23px] font-normal leading-tight tracking-[-0.02em] text-stone-900">{section.title}</h2>
                <div className="flex max-w-[680px] flex-col gap-4 text-[16px] leading-[1.7] text-stone-600">
                  {section.body}
                </div>
              </section>
            ))}
          </div>
        </div>
      </Band>
      <Spacer />
      <NextStep title="Something missing or unclear? Tell us on GitHub.">
        <ButtonLink href={`${REPO_URL}/issues`}>Open an issue</ButtonLink>
        <ButtonLink href="/checks" variant="secondary">
          All checks
        </ButtonLink>
      </NextStep>
    </SitePage>
  );
}
