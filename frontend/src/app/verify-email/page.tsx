"use client";

import React, { useState, useEffect, Suspense } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { CheckCircle2, AlertCircle, Loader2, ArrowLeft } from "lucide-react";
import { AeqiLogo } from "@/components/landing/Icons";
import { api, ApiError } from "@/lib/api";

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const token = searchParams.get("token");

  const [isLoading, setIsLoading] = useState(Boolean(token));
  const [isSuccess, setIsSuccess] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(
    token ? null : "Missing email verification token. Please check your verification link."
  );

  // Resend form state
  const [resendEmail, setResendEmail] = useState("");
  const [isResending, setIsResending] = useState(false);
  const [resendStatus, setResendStatus] = useState<{ type: "success" | "error"; message: string } | null>(null);

  const hasCalledRef = React.useRef(false);

  useEffect(() => {
    if (!token || hasCalledRef.current) return;
    hasCalledRef.current = true;

    api
      .verifyEmail(token)
      .then(() => {
        setIsSuccess(true);
        setIsLoading(false);
      })
      .catch((err: unknown) => {
        if (
          err instanceof ApiError &&
          (err.error === "token_invalid_or_expired" || err.error === "invalid_or_expired_token")
        ) {
          setErrorMessage("This verification token has expired or has already been used.");
        } else {
          const msg = err instanceof Error ? err.message : "Failed to verify email address.";
          setErrorMessage(msg);
        }
        setIsLoading(false);
      });
  }, [token]);

  const handleResend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resendEmail.trim()) return;

    setIsResending(true);
    setResendStatus(null);

    try {
      await api.resendVerification(resendEmail.trim());
      setResendStatus({
        type: "success",
        message: "If an unverified account exists for that email, a verification link has been sent.",
      });
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 429) {
        setResendStatus({
          type: "error",
          message: `Rate limited. Please wait ${err.retryAfter || 60} seconds before requesting another email.`,
        });
      } else {
        const msg = err instanceof Error ? err.message : "Failed to send verification link.";
        setResendStatus({
          type: "error",
          message: msg,
        });
      }
    } finally {
      setIsResending(false);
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
          {isLoading ? (
            <div className="py-12 text-center">
              <Loader2 className="size-8 animate-spin text-stone-700 mx-auto mb-4" />
              <h1 className="text-base font-semibold text-stone-900">
                Verifying your email address...
              </h1>
              <p className="text-xs text-stone-500 mt-1">
                Connecting to Aeqi authentication service.
              </p>
            </div>
          ) : isSuccess ? (
            <div className="text-center py-4">
              <div className="mx-auto flex size-12 items-center justify-center rounded-full bg-emerald-100 text-emerald-700 mb-4">
                <CheckCircle2 className="size-7" />
              </div>
              <h1 className="text-xl font-semibold text-stone-950">
                Email Verified Successfully
              </h1>
              <p className="text-xs sm:text-sm text-stone-600 mt-2 leading-relaxed">
                Your email has been verified. You now have full access to contract uploads,
                tampering detection, and risk analysis.
              </p>
              <div className="mt-6">
                <Link
                  href="/app"
                  className="inline-flex h-10 w-full items-center justify-center rounded-md bg-stone-900 px-4 font-mono text-xs uppercase tracking-wider text-white shadow-xs hover:bg-stone-800 transition-colors"
                >
                  Go to Workbench
                </Link>
              </div>
            </div>
          ) : (
            <div>
              <div className="flex items-start gap-3 mb-4">
                <div className="size-9 rounded-full bg-red-100 text-red-600 flex items-center justify-center shrink-0 mt-0.5">
                  <AlertCircle className="size-5" />
                </div>
                <div>
                  <h1 className="text-base font-semibold text-stone-950">
                    Verification Link Expired or Invalid
                  </h1>
                  <p className="text-xs text-stone-600 mt-1">
                    {errorMessage}
                  </p>
                </div>
              </div>

              <div className="border-t border-stone-200 pt-5 mt-5">
                <h2 className="text-xs font-semibold uppercase tracking-wider text-stone-700 mb-2">
                  Request a New Verification Link
                </h2>
                <form onSubmit={handleResend} className="space-y-3">
                  <div>
                    <label htmlFor="resendEmail" className="sr-only">
                      Email address
                    </label>
                    <input
                      id="resendEmail"
                      type="email"
                      required
                      value={resendEmail}
                      onChange={(e) => setResendEmail(e.target.value)}
                      placeholder="counsel@example.com"
                      className="h-10 w-full rounded-md border border-stone-300 bg-white px-3 text-xs text-stone-900 placeholder:text-stone-400 focus:outline-none focus:ring-1 focus:ring-stone-900"
                    />
                  </div>
                  <button
                    type="submit"
                    disabled={isResending}
                    className="flex h-10 w-full items-center justify-center gap-2 rounded-md bg-stone-900 px-4 font-mono text-xs uppercase tracking-wider text-white shadow-xs hover:bg-stone-800 transition-colors disabled:opacity-50 cursor-pointer"
                  >
                    {isResending && <Loader2 className="size-3.5 animate-spin" />}
                    <span>{isResending ? "Sending link..." : "Resend Verification Email"}</span>
                  </button>
                </form>

                {resendStatus && (
                  <p
                    className={`mt-3 text-[11px] font-mono p-2.5 rounded border ${
                      resendStatus.type === "error"
                        ? "text-red-700 bg-red-50 border-red-200"
                        : "text-stone-700 bg-stone-100 border-stone-200"
                    }`}
                  >
                    {resendStatus.message}
                  </p>
                )}
              </div>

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

export default function VerifyEmailPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center bg-stone-100">
          <Loader2 className="size-6 animate-spin text-stone-600" />
        </div>
      }
    >
      <VerifyEmailContent />
    </Suspense>
  );
}
