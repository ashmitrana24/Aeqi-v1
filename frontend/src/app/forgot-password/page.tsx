"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ArrowLeft, Loader2, CheckCircle2, AlertCircle, KeyRound } from "lucide-react";
import { AeqiLogo } from "@/components/landing/Icons";
import { api, ApiError } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isSubmitted, setIsSubmitted] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);

    if (!email.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setErrorMessage("Please enter a valid email address.");
      return;
    }

    setIsLoading(true);

    try {
      await api.requestPasswordReset(email.trim());
      setIsSubmitted(true);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 429) {
        setErrorMessage(`Rate limit exceeded. Please wait ${err.retryAfter || 60} seconds before trying again.`);
      } else {
        const msg = err instanceof Error ? err.message : "Failed to request password reset.";
        setErrorMessage(msg);
      }
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-stone-100 flex flex-col justify-between p-4 sm:p-6 font-sans">
      <header className="max-w-md mx-auto w-full pt-8 flex items-center justify-between">
        <Link href="/" aria-label="Aeqi Home" className="inline-flex items-center">
          <AeqiLogo
            markClassName="h-8 w-auto aspect-[444/378]"
            textClassName="text-[26px]"
            className="text-stone-900"
          />
        </Link>
      </header>

      <main className="max-w-md mx-auto w-full my-auto">
        <div className="border border-stone-300 bg-white p-6 sm:p-8 rounded-xs shadow-sm">
          {isSubmitted ? (
            <div className="text-center py-4">
              <div className="mx-auto flex size-12 items-center justify-center rounded-full bg-emerald-100 text-emerald-700 mb-4">
                <CheckCircle2 className="size-7" />
              </div>
              <h1 className="text-xl font-semibold text-stone-950">
                Check Your Email
              </h1>
              <p className="text-xs sm:text-sm text-stone-600 mt-2 leading-relaxed">
                If an account exists for <strong className="font-semibold text-stone-900">{email}</strong>,
                we have dispatched a secure password reset link.
              </p>
              <div className="mt-6 border-t border-stone-200 pt-4">
                <Link
                  href="/login"
                  className="inline-flex items-center gap-1.5 text-xs text-stone-600 hover:text-stone-950 underline transition-colors"
                >
                  <ArrowLeft className="size-3.5" />
                  <span>Return to Sign In</span>
                </Link>
              </div>
            </div>
          ) : (
            <div>
              <div className="flex items-center gap-2.5 mb-2">
                <div className="size-8 rounded-full bg-stone-100 text-stone-700 flex items-center justify-center shrink-0">
                  <KeyRound className="size-4" />
                </div>
                <h1 className="text-xl font-semibold tracking-tight text-stone-950">
                  Reset Password
                </h1>
              </div>

              <p className="text-xs text-stone-600 mb-6 leading-relaxed">
                Enter your account email address and we will send you a single-use token to create a new password.
              </p>

              {errorMessage && (
                <div
                  role="alert"
                  className="mb-4 flex items-start gap-2.5 rounded-md border border-red-200 bg-red-50 p-3 text-xs text-red-700"
                >
                  <AlertCircle className="size-4 shrink-0 text-red-600 mt-0.5" />
                  <span>{errorMessage}</span>
                </div>
              )}

              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <label htmlFor="email" className="block text-xs font-medium text-stone-700 mb-1">
                    Email address
                  </label>
                  <input
                    id="email"
                    type="email"
                    required
                    autoComplete="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="counsel@example.com"
                    className="h-10 w-full rounded-md border border-stone-300 bg-white px-3 text-sm text-stone-900 placeholder:text-stone-400 focus:outline-none focus:ring-1 focus:ring-stone-900"
                  />
                </div>

                <button
                  type="submit"
                  disabled={isLoading}
                  className="flex h-10 w-full items-center justify-center gap-2 rounded-md bg-stone-900 px-4 font-mono text-xs uppercase tracking-wider text-white shadow-xs hover:bg-stone-800 transition-colors disabled:opacity-50 cursor-pointer"
                >
                  {isLoading && <Loader2 className="size-3.5 animate-spin" />}
                  <span>{isLoading ? "Sending link..." : "Send Reset Link"}</span>
                </button>
              </form>

              <div className="mt-6 border-t border-stone-200 pt-4 text-center">
                <Link
                  href="/login"
                  className="inline-flex items-center gap-1.5 text-xs text-stone-600 hover:text-stone-950 underline transition-colors"
                >
                  <ArrowLeft className="size-3.5" />
                  <span>Return to Sign In</span>
                </Link>
              </div>
            </div>
          )}
        </div>
      </main>

      <footer className="max-w-md mx-auto w-full text-center text-xs text-stone-400 pb-4">
        Aeqi is an educational student project. Flags items for human review.
      </footer>
    </div>
  );
}
