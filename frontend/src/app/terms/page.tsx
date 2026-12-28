import React from "react";
import Link from "next/link";
import { Navbar } from "@/components/landing/Navbar";
import { Footer } from "@/components/landing/Footer";
import { ArrowLeft } from "lucide-react";

export const metadata = {
  title: "Terms of Service — Aeqi",
  description: "Terms of service and educational project disclaimer for Aeqi.",
};

export default function TermsPage() {
  return (
    <div className="hue-sky min-h-screen bg-(--hue-wash) text-stone-900 selection:bg-blue-100 selection:text-stone-900 flex flex-col font-sans">
      <Navbar />

      <main className="pt-24 pb-16 px-4 sm:px-6 flex-1 max-w-4xl mx-auto w-full">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-xs font-mono uppercase tracking-wider text-stone-600 hover:text-blue-03 mb-8 transition-colors"
        >
          <ArrowLeft className="size-3.5" />
          Back to Home
        </Link>

        <article className="border border-stone-300 bg-white p-6 sm:p-10 shadow-xs rounded-xs">
          <div className="border-b border-stone-200 pb-6 mb-8">
            <span className="font-mono text-xs uppercase tracking-widest text-(--hue-ink) font-semibold">
              Terms & Conditions
            </span>
            <h1 className="text-3xl font-semibold tracking-tight text-stone-950 mt-1">
              Terms of Service
            </h1>
            <p className="text-xs text-stone-500 mt-2 font-mono">
              Last updated: October 2026 • Student & Educational Project
            </p>
          </div>

          <div className="space-y-6 text-sm leading-relaxed text-stone-700">
            <section className="bg-amber-50 border border-amber-200 p-4 rounded-xs text-amber-950">
              <h2 className="text-sm font-semibold mb-1 text-amber-900 uppercase tracking-wider font-mono">
                Important Disclaimer: Not Legal Advice
              </h2>
              <p className="text-xs sm:text-sm">
                Aeqi is an experimental software project built for demonstration and educational purposes.
                It flags potential items for human review. It is NOT legal advice, does NOT detect fraud, does NOT
                certify contracts as valid, safe, or legally binding, and is NOT a substitute for qualified legal counsel.
              </p>
            </section>

            <section>
              <h2 className="text-base font-semibold text-stone-900 mb-2">1. Use of the Service</h2>
              <p>
                By using Aeqi, you acknowledge that you are using an academic demonstration tool. You agree
                not to upload sensitive confidential documents that you do not own or lack permission to analyze.
              </p>
              <p className="mt-2">
                Aeqi and its code belong to its owner, and all rights are reserved. You may not copy, resell or
                offer Aeqi to others as your own service without written permission.
              </p>
            </section>

            <section>
              <h2 className="text-base font-semibold text-stone-900 mb-2">2. Processing Limitations</h2>
              <p>
                The automated pipeline is optimized for English language contracts and PDF or Word files that
                contain text. Non-English documents, scans, and password-protected PDFs are subject to extraction
                limits or rejection.
              </p>
            </section>

            <section>
              <h2 className="text-base font-semibold text-stone-900 mb-2">3. User Responsibility & Human Review</h2>
              <p>
                Automated flags, severity ratings, clause categorization, and contradiction indicators are heuristic and
                model-generated outputs intended strictly to guide human review. Users must independently verify all contract
                terms with qualified legal professionals before taking any commercial, financial, or legal action.
              </p>
            </section>

            <section>
              <h2 className="text-base font-semibold text-stone-900 mb-2">4. Disclaimers of Warranties</h2>
              <p>
                This software is provided &quot;as is&quot;, without warranty of any kind, express or implied, including but
                not limited to the warranties of merchantability, fitness for a particular purpose, and non-infringement.
              </p>
            </section>
          </div>
        </article>
      </main>

      <Footer />
    </div>
  );
}
