"use client";

import React, { useState, Suspense } from "react";
import Link from "next/link";
import { useSearchParams, useRouter } from "next/navigation";
import { Eye, EyeOff, Loader2, AlertCircle, CheckCircle2, LockKeyhole } from "lucide-react";
import { AeqiLogo } from "@/components/landing/Icons";
import { api, ApiError } from "@/lib/api";
import { getPasswordReasonMessage } from "@/lib/utils";

function ResetPasswordForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const token = searchParams.get("token") || "";

  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);

    if (!token) {
      setErrorMessage("Missing password reset token. Please check your reset link.");
      return;
    }

    if (password.length < 12) {
      setErrorMessage("Password must be at least 12 characters.");
      return;
    }

    if (password !== confirmPassword) {
      setErrorMessage("Passwords do not match.");
      return;
    }

    setIsLoading(true);

    try {
      await api.resetPassword({
        token,
        new_password: password,
      });
      setIsSuccess(true);
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        if (err.error === "weak_password") {
          setErrorMessage(getPasswordReasonMessage(err.reason) || err.detail);
        } else if (err.error === "invalid_or_expired_token") {
          setErrorMessage("This password reset token has expired or has already been used.");
        } else {
          setErrorMessage(err.detail || "Failed to reset password.");
        }
      } else {
        const msg = err instanceof Error ? err.message : "Failed to reset password.";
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
          {isSuccess ? (
            <div className="text-center py-4">
              <div className="mx-auto flex size-12 items-center justify-center rounded-full bg-emerald-100 text-emerald-700 mb-4">
                <CheckCircle2 className="size-7" />
              </div>
              <h1 className="text-xl font-semibold text-stone-950">
                Password Reset Successfully
              </h1>
              <p className="text-xs sm:text-sm text-stone-600 mt-2 leading-relaxed">
                Your password has been updated and existing sessions have been terminated.
                You can now log in with your new password.
              </p>
              <div className="mt-6">
                <button
                  type="button"
                  onClick={() => router.push("/login")}
                  className="inline-flex h-10 w-full items-center justify-center rounded-md bg-stone-900 px-4 font-mono text-xs uppercase tracking-wider text-white shadow-xs hover:bg-stone-800 transition-colors cursor-pointer"
                >
                  Sign in with New Password
                </button>
              </div>
            </div>
          ) : (
            <div>
              <div className="flex items-center gap-2.5 mb-2">
                <div className="size-8 rounded-full bg-stone-100 text-stone-700 flex items-center justify-center shrink-0">
                  <LockKeyhole className="size-4" />
                </div>
                <h1 className="text-xl font-semibold tracking-tight text-stone-950">
                  Create New Password
                </h1>
              </div>

              <p className="text-xs text-stone-600 mb-6 leading-relaxed">
                Choose a strong password with at least 12 characters.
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
                  <label htmlFor="newPassword" className="block text-xs font-medium text-stone-700 mb-1">
                    New password
                  </label>
                  <div className="relative">
                    <input
                      id="newPassword"
                      type={showPassword ? "text" : "password"}
                      required
                      autoComplete="new-password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="••••••••••••"
                      className="h-10 w-full rounded-md border border-stone-300 bg-white px-3 pr-10 text-sm text-stone-900 placeholder:text-stone-400 focus:outline-none focus:ring-1 focus:ring-stone-900"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      aria-label={showPassword ? "Hide password" : "Show password"}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-stone-400 hover:text-stone-700 p-1"
                    >
                      {showPassword ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                    </button>
                  </div>
                  <p className="mt-1 text-[11px] text-stone-500 font-mono">
                    Must be 12+ characters and not easily guessable.
                  </p>
                </div>

                <div>
                  <label htmlFor="confirmPassword" className="block text-xs font-medium text-stone-700 mb-1">
                    Confirm new password
                  </label>
                  <input
                    id="confirmPassword"
                    type={showPassword ? "text" : "password"}
                    required
                    autoComplete="new-password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="••••••••••••"
                    className="h-10 w-full rounded-md border border-stone-300 bg-white px-3 text-sm text-stone-900 placeholder:text-stone-400 focus:outline-none focus:ring-1 focus:ring-stone-900"
                  />
                </div>

                <button
                  type="submit"
                  disabled={isLoading}
                  className="flex h-10 w-full items-center justify-center gap-2 rounded-md bg-stone-900 px-4 font-mono text-xs uppercase tracking-wider text-white shadow-xs hover:bg-stone-800 transition-colors disabled:opacity-50 cursor-pointer"
                >
                  {isLoading && <Loader2 className="size-3.5 animate-spin" />}
                  <span>{isLoading ? "Updating password..." : "Update Password"}</span>
                </button>
              </form>

              <div className="mt-6 border-t border-stone-200 pt-4 text-center">
                <Link
                  href="/login"
                  className="text-xs text-stone-600 hover:text-stone-950 underline transition-colors"
                >
                  Cancel and Return to Sign In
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

export default function ResetPasswordPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center bg-stone-100">
          <Loader2 className="size-6 animate-spin text-stone-600" />
        </div>
      }
    >
      <ResetPasswordForm />
    </Suspense>
  );
}
