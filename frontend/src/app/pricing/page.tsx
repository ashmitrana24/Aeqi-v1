import React from "react";
import { Check, Plus } from "lucide-react";
import { Band, ButtonLink, FOCUS, NextStep, PageHero, SectionTitle, SitePage, Spacer } from "@/components/site/SiteShell";
import { DISCLAIMERS } from "@/lib/constants/disclaimers";
import { CONTACT_EMAIL } from "@/lib/constants/site-nav";

export const metadata = {
  title: "Pricing — Aeqi",
  description: "Aeqi is open by invitation. No price has been set and no payment is taken.",
};

const INCLUDED = [
  "Integrity score, with the evidence",
  "Clause risk score",
  "Key terms on one page",
  "Compare two versions",
  "PDF report to download",
  "PDF and Word files, up to 25 MB",
];

const FAQ = [
  {
    question: "What does it cost today?",
    answer: "Nothing. The app is open to invited people only, and it takes no payment.",
  },
  {
    question: "Will it cost something later?",
    answer: "We plan to charge for the app later. We have not decided the price or what it will include. It will be on this page before anyone is asked to pay.",
  },
  {
    question: "How do I get an invitation?",
    answer: "Invitations go to a small group of testers for now. If you received a code, enter it when you sign up. There is no public waiting list yet.",
  },
  {
    question: "Can I try it without an invitation?",
    answer: "Not the app itself. The samples page shows real results for three contracts, and anyone can open it.",
  },
  {
    question: "Can I delete my contracts?",
    answer: "Yes. You can delete one contract, all of them, or your whole account in the settings.",
  },
  {
    question: "Is it legal advice?",
    answer: DISCLAIMERS.STUDENT_PROJECT,
  },
];

export default function PricingPage() {
  return (
    <SitePage hue="sage">
      <PageHero
        before="Open by invitation,"
        highlight="no payment today"
        intro="Aeqi is being tested with a small group. We have not set a price yet, so we do not show one."
        actions={
          <>
            <ButtonLink href="/login?mode=signup">I have an invitation</ButtonLink>
            <ButtonLink href="/samples" variant="secondary">
              Try the samples
            </ButtonLink>
          </>
        }
      >
        <div className="rounded-xs border border-stone-300 bg-white shadow-sm">
          <div className="border-b border-stone-200 p-6 sm:p-8">
            <h2 className="text-[15px] text-stone-600">Invited testers</h2>
            <p className="mt-1 text-[34px] leading-tight tracking-[-0.03em] text-stone-900">No charge</p>
          </div>
          <ul className="flex flex-col gap-3.5 p-6 sm:p-8">
            {INCLUDED.map((item, index) => (
              <li key={item} className="flex items-start gap-3 text-[15px] leading-snug text-stone-800">
                <span
                  className="mt-px flex size-5 shrink-0 items-center justify-center rounded-xs border border-(--hue-line) bg-(--hue-tint) text-(--hue-ink) transition-[scale,opacity] duration-300 motion-reduce:transition-none starting:scale-50 starting:opacity-0"
                  style={{ transitionDelay: `${200 + index * 70}ms` }}
                >
                  <Check aria-hidden="true" className="size-3.5" />
                </span>
                {item}
              </li>
            ))}
          </ul>
        </div>
      </PageHero>
      <Spacer />
      <Band id="faq" label="Questions">
        <SectionTitle title="Questions" />
        <div className="grid gap-px bg-stone-200 lg:grid-cols-2 lg:items-start">
          {[FAQ.slice(0, 3), FAQ.slice(3)].map((column, i) => (
            <div key={i} className="flex h-full flex-col gap-px bg-stone-200 lg:bg-stone-50">
              {column.map((item) => (
                <details key={item.question} className="group border-stone-200 bg-stone-50 transition-colors hover:bg-(--hue-wash) open:bg-white lg:border-b">
                  <summary
                    className={`flex cursor-pointer list-none items-center justify-between gap-4 px-6 py-5 text-[16.5px] text-stone-900 md:px-8 lg:px-10 [&::-webkit-details-marker]:hidden ${FOCUS} focus-visible:-outline-offset-2`}
                  >
                    {item.question}
                    <Plus
                      aria-hidden="true"
                      strokeWidth={1.5}
                      className="size-5 shrink-0 text-(--hue-ink) transition-transform duration-300 group-open:rotate-45"
                    />
                  </summary>
                  <p className="max-w-xl px-6 pb-6 text-[15px] font-light leading-relaxed text-stone-600 transition-[translate,opacity] duration-300 starting:-translate-y-1 starting:opacity-0 md:px-8 lg:px-10">
                    {item.answer}
                  </p>
                </details>
              ))}
            </div>
          ))}
        </div>
      </Band>
      <Spacer />
      <NextStep title="Have another question? Write to us.">
        <ButtonLink href={`mailto:${CONTACT_EMAIL}`}>Ask a question</ButtonLink>
        <ButtonLink href="/docs" variant="secondary">
          Read the docs
        </ButtonLink>
      </NextStep>
    </SitePage>
  );
}
