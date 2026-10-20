import React from "react";
import Link from "next/link";
import { Navbar } from "@/components/landing/Navbar";
import { Footer } from "@/components/landing/Footer";
import { ArrowLeft } from "lucide-react";

export const metadata = {
  title: "Privacy Policy — Aeqi",
  description: "Privacy policy and data handling principles for Aeqi.",
};

export default function PrivacyPage() {
  return (
    <div className="min-h-screen bg-stone-100 text-stone-900 selection:bg-blue-100 selection:text-stone-900 flex flex-col font-sans">
      <Navbar />

      <main className="pt-24 pb-16 px-4 sm:px-6 flex-1 max-w-4xl mx-auto w-full">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-xs font-mono uppercase tracking-wider text-stone-500 hover:text-stone-900 mb-8 transition-colors"
        >
          <ArrowLeft className="size-3.5" />
          Back to Home
        </Link>

        <article className="border border-stone-300 bg-white p-6 sm:p-10 shadow-xs rounded-xs">
          <div className="border-b border-stone-200 pb-6 mb-8">
            <span className="font-mono text-xs uppercase tracking-widest text-teal-700 font-semibold">
              Legal & Privacy
            </span>
            <h1 className="text-3xl font-semibold tracking-tight text-stone-950 mt-1">
              Privacy Policy
            </h1>
            <p className="text-xs text-stone-500 mt-2 font-mono">
              Last updated: October 2026 • Student & Educational Project
            </p>
          </div>

          <div className="space-y-6 text-sm leading-relaxed text-stone-700">
            <section>
              <h2 className="text-base font-semibold text-stone-900 mb-2">1. Educational Project Notice</h2>
              <p>
                Aeqi is an educational, student-developed research project demonstrating contract parsing,
                integrity verification, and risk analysis. It is not an enterprise legal service, law firm, or
                certified compliance auditor.
              </p>
            </section>

            <section>
              <h2 className="text-base font-semibold text-stone-900 mb-2">2. Document Storage & Multi-Tenant Isolation</h2>
              <p>
                Uploaded documents and contracts are stored securely with strict per-user database row-level isolation.
                Our architecture enforces a 404-isolation policy: documents are only accessible to the account that uploaded them.
                When you delete a document or delete your account, associated files and records are permanently removed.
              </p>
            </section>

            <section>
              <h2 className="text-base font-semibold text-stone-900 mb-2">3. Third-Party AI & Consent</h2>
              <p>
                Aeqi performs core parsing, OCR analysis, and rule checking locally on the application stack.
                The conversational assistant is completely optional. No contract text or extracted clauses
                are transmitted to external cloud LLM providers unless you explicitly configure or opt in to cloud-assisted Q&amp;A.
                When cloud analysis is enabled, identifying information is masked and hidden text is never transmitted.
              </p>
            </section>

            <section>
              <h2 className="text-base font-semibold text-stone-900 mb-2">4. Cookies &amp; Authentication</h2>
              <p>
                We use secure, HTTP-only first-party cookies for session management (<code>cg_session</code>) and CSRF protection
                (<code>cg_csrf</code>). We do not store sensitive auth tokens in browser localStorage, and we do not use third-party
                tracking or advertising cookies.
              </p>
            </section>

            <section>
              <h2 className="text-base font-semibold text-stone-900 mb-2">5. Data Retention &amp; Account Deletion</h2>
              <p>
                You have full control over your data. You may delete individual contracts, purge all uploaded documents,
                or permanently delete your entire account and all associated data at any time via Account Settings.
              </p>
            </section>
          </div>
        </article>
      </main>

      <Footer />
    </div>
  );
}
