"use client";

import React, { useState, useEffect, Suspense } from "react";
import Link from "next/link";
// For the hidden "Trusted by" row: import Image from "next/image";
import { useRouter, useSearchParams } from "next/navigation";
import { Eye, EyeOff, Loader2, AlertCircle, CheckCircle2 } from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import { AeqiLogo } from "@/components/landing/Icons";
import { HeroIsometricDrawing } from "@/components/landing/HeroIsometricDrawing";
import { api, ApiError } from "@/lib/api";
import { isValidNextPath, sanitizeNextPath, getPasswordReasonMessage } from "@/lib/utils";

// HIDDEN with the "Trusted by" row below.
// const TRUSTED_COMPANIES = [
//   { name: "C.H. ROBINSON", logo: "/images/companies/ch-robinson.svg", height: 26 },
//   { name: "AMGEN", logo: "/images/companies/amgen.svg", height: 20 },
//   { name: "First American", logo: "/images/companies/first-american-new.png", height: 22 },
//   { name: "Valon", logo: "/images/companies/valon.png", height: 22 },
//   { name: "flatiron", logo: "/images/companies/flatiron.png", height: 22 },
//   { name: "checkr", logo: "/images/companies/checkr.svg", height: 20 },
// ];

function AuthForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const queryClient = useQueryClient();

  const initialMode = searchParams.get("mode") === "signup" ? "signup" : "login";
  const [mode, setMode] = useState<"login" | "signup">(initialMode);


  // Form Fields
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  // Beta invite links look like /login?mode=signup&invite=CODE
  const [inviteCode, setInviteCode] = useState(searchParams.get("invite") ?? "");
  const [rememberMe, setRememberMe] = useState(false);
  const [agreedToTerms, setAgreedToTerms] = useState(false);

  // UI State
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [generalError, setGeneralError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [retryAfterSeconds, setRetryAfterSeconds] = useState<number | null>(null);
  const [signupSuccessEmail, setSignupSuccessEmail] = useState<string | null>(null);
  const [resendStatus, setResendStatus] = useState<{ type: "success" | "error"; message: string } | null>(null);
  const [isResending, setIsResending] = useState(false);

  // Countdown timer for rate limiting/lockout
  useEffect(() => {
    if (retryAfterSeconds === null || retryAfterSeconds <= 0) return;
    const interval = setInterval(() => {
      setRetryAfterSeconds((prev) => (prev && prev > 1 ? prev - 1 : null));
    }, 1000);
    return () => clearInterval(interval);
  }, [retryAfterSeconds]);

  const rawNext = searchParams.get("next");
  const nextPath = sanitizeNextPath(rawNext, "/app");

  const switchMode = (newMode: "login" | "signup") => {
    setMode(newMode);
    setGeneralError(null);
    setFieldErrors({});
    setRetryAfterSeconds(null);
    setSignupSuccessEmail(null);
    router.replace(`/login?mode=${newMode}${rawNext && isValidNextPath(rawNext) ? `&next=${encodeURIComponent(rawNext)}` : ""}`);
  };

  const handleResend = async () => {
    if (!signupSuccessEmail) return;
    setIsResending(true);
    setResendStatus(null);
    try {
      await api.resendVerification(signupSuccessEmail);
      setResendStatus({
        type: "success",
        message: "A new verification link has been sent to your email.",
      });
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 429) {
        setResendStatus({
          type: "error",
          message: `Rate limit reached. Please try again in ${err.retryAfter || 60} seconds.`,
        });
      } else {
        const msg = err instanceof Error ? err.message : "Failed to resend verification email. Please try again later.";
        setResendStatus({
          type: "error",
          message: msg,
        });
      }
    } finally {
      setIsResending(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setGeneralError(null);
    setFieldErrors({});

    const newFieldErrors: Record<string, string> = {};

    if (!email.trim()) {
      newFieldErrors.email = "Email address is required.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      newFieldErrors.email = "Please enter a valid email address.";
    }

    if (!password) {
      newFieldErrors.password = "Password is required.";
    } else if (password.length < 12) {
      newFieldErrors.password = "Password must be at least 12 characters.";
    }

    if (mode === "signup") {
      if (!fullName.trim()) {
        newFieldErrors.fullName = "Full name is required.";
      }
      if (!agreedToTerms) {
        newFieldErrors.terms = "You must agree to the Terms of Service and Privacy Policy.";
      }
    }

    if (Object.keys(newFieldErrors).length > 0) {
      setFieldErrors(newFieldErrors);
      return;
    }

    setIsLoading(true);

    try {
      if (mode === "signup") {
        await api.signup({
          email: email.trim(),
          password,
          full_name: fullName.trim(),
          invite_code: inviteCode.trim() || undefined,
        });
        setSignupSuccessEmail(email.trim());
      } else {
        await api.login({
          email: email.trim(),
          password,
          remember_me: rememberMe,
        });
        queryClient.clear();
        router.push(nextPath);
      }
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        if (err.status === 429) {
          const seconds = err.retryAfter || 60;
          setRetryAfterSeconds(seconds);
          setGeneralError(
            err.error === "account_locked"
              ? `Too many failed attempts. Account temporarily locked.`
              : `Too many requests. Please wait.`
          );
        } else if (err.error === "weak_password") {
          const hint = getPasswordReasonMessage(err.reason) || err.detail;
          setFieldErrors({ password: hint });
        } else if (err.error === "email_already_registered") {
          setFieldErrors({ email: "An account with this email already exists." });
        } else if (err.error === "invalid_credentials") {
          setGeneralError("Invalid email or password.");
        } else if (err.error === "invalid_invite") {
          setFieldErrors({ inviteCode: "This invite code is not valid or has been used up." });
        } else if (err.error === "invalid_email") {
          setFieldErrors({ email: "Please enter a valid email address." });
        } else {
          setGeneralError(err.detail || "An unexpected error occurred. Please try again.");
        }
      } else {
        const msg = err instanceof Error ? err.message : "Failed to connect to authentication service.";
        setGeneralError(msg);
      }
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen lg:h-screen w-full flex flex-col lg:flex-row bg-white text-stone-900 selection:bg-blue-100 selection:text-blue-900 font-sans overflow-y-auto lg:overflow-hidden">
      {/* ────────────────────────────────────────────────────────── */}
      {/* LEFT PANEL: AUTH FORM & BRANDING                          */}
      {/* ────────────────────────────────────────────────────────── */}
      <div className="w-full lg:w-[48%] xl:w-[45%] min-h-screen lg:h-full flex flex-col justify-between p-6 sm:p-8 lg:p-8 xl:p-10 bg-[#fafaf9] relative z-20">
        {/* Top Header / Logo */}
        <div className="flex items-center justify-between shrink-0 relative z-20">
          <Link
            href="/"
            className="inline-flex items-center group transition-transform hover:opacity-90"
            aria-label="Aeqi Home"
          >
            <AeqiLogo
              decorative
              logoClassName="h-8 sm:h-9 w-auto"
              className="text-stone-900"
            />
          </Link>
        </div>

        {/* Center Main Form Framed with Architectural Precision */}
        <div className="w-full max-w-[420px] mx-auto my-auto relative z-10">
          <div className="relative border border-stone-200/80 bg-white/80 p-5 sm:p-7 rounded-xs shadow-[0_1px_3px_rgba(0,0,0,0.03)] backdrop-blur-xs">
            {/* 4 Architectural Corner Dots */}
            <div className="absolute top-2.5 left-2.5 size-1 rounded-full bg-stone-300 pointer-events-none" />
            <div className="absolute top-2.5 right-2.5 size-1 rounded-full bg-stone-300 pointer-events-none" />
            <div className="absolute bottom-2.5 left-2.5 size-1 rounded-full bg-stone-300 pointer-events-none" />
            <div className="absolute bottom-2.5 right-2.5 size-1 rounded-full bg-stone-300 pointer-events-none" />
            {signupSuccessEmail ? (
              <div
                role="status"
                aria-live="polite"
                className="rounded-md border border-emerald-200 bg-emerald-50/90 p-5 text-center"
              >
                <div className="mx-auto flex size-10 items-center justify-center rounded-full bg-emerald-100 text-emerald-700 font-bold mb-3">
                  <CheckCircle2 className="size-6 text-emerald-600" />
                </div>
                <h1 className="text-base font-semibold text-emerald-950">
                  Check your email
                </h1>
                <p className="text-xs sm:text-[13px] text-emerald-800 mt-1.5 leading-relaxed">
                  We sent a secure verification link to{" "}
                  <strong className="font-semibold text-emerald-950">{signupSuccessEmail}</strong>.
                  Please verify your address to start analyzing contracts.
                </p>

                <div className="mt-5 flex flex-col gap-2">
                  <button
                    type="button"
                    onClick={handleResend}
                    disabled={isResending}
                    className="inline-flex items-center justify-center rounded-md bg-emerald-700 px-4 py-2 font-mono text-xs uppercase tracking-wider text-white shadow-xs hover:bg-emerald-800 transition-colors disabled:opacity-50 cursor-pointer"
                  >
                    {isResending ? "Sending..." : "Resend verification email"}
                  </button>

                  <button
                    type="button"
                    onClick={() => switchMode("login")}
                    className="mt-2 inline-block font-mono text-[11px] text-emerald-900 underline hover:text-emerald-950 cursor-pointer"
                  >
                    Return to sign in
                  </button>
                </div>

                {resendStatus && (
                  <p
                    className={`mt-3 text-[11.5px] font-mono p-2 rounded ${
                      resendStatus.type === "error"
                        ? "text-red-700 bg-red-50 border border-red-200"
                        : "text-emerald-900 bg-emerald-100/70"
                    }`}
                  >
                    {resendStatus.message}
                  </p>
                )}
              </div>
            ) : (
              <div>
                {/* Header Titles & Mode Switcher */}
                <div className="mb-6">
                  <div className="flex items-center justify-between mb-1.5">
                    <h1 className="text-[24px] sm:text-[26px] font-semibold tracking-[-0.02em] text-stone-950 leading-tight">
                      {mode === "login" ? "Sign in to Aeqi" : "Create an account"}
                    </h1>
                  </div>

                  <div className="flex items-center gap-1.5 text-[13px] text-stone-500">
                    <span>
                      {mode === "login"
                        ? "Don't have an account yet?"
                        : "Already have an account?"}
                    </span>
                    <button
                      type="button"
                      onClick={() => switchMode(mode === "login" ? "signup" : "login")}
                      className="font-medium text-stone-900 underline hover:text-stone-700 transition-colors cursor-pointer"
                    >
                      {mode === "login" ? "Sign up" : "Sign in"}
                    </button>
                  </div>
                </div>

                {/* General / Rate-Limit Error Banner */}
                {generalError && (
                  <div
                    role="alert"
                    aria-live="assertive"
                    className="mb-4 flex items-start gap-2.5 rounded-md border border-red-200 bg-red-50 p-3 text-xs text-red-700"
                  >
                    <AlertCircle className="size-4 shrink-0 text-red-600 mt-0.5" />
                    <div className="flex-1">
                      <span>{generalError}</span>
                      {retryAfterSeconds !== null && retryAfterSeconds > 0 && (
                        <p className="mt-1 font-mono font-medium text-red-900">
                          Retry available in {retryAfterSeconds}s
                        </p>
                      )}
                    </div>
                  </div>
                )}

                {/* Main Auth Form */}
                <form onSubmit={handleSubmit} noValidate className="space-y-4">
                  {mode === "signup" && (
                    <div>
                      <label
                        htmlFor="fullName"
                        className="block font-sans text-[12.5px] font-medium text-stone-700 mb-1"
                      >
                        Full name
                      </label>
                      <input
                        id="fullName"
                        type="text"
                        autoComplete="name"
                        value={fullName}
                        onChange={(e) => {
                          setFullName(e.target.value);
                          if (fieldErrors.fullName) {
                            setFieldErrors((prev) => ({ ...prev, fullName: "" }));
                          }
                        }}
                        placeholder="Jane Counsel"
                        aria-invalid={Boolean(fieldErrors.fullName)}
                        aria-describedby={fieldErrors.fullName ? "fullName-error" : undefined}
                        className={`h-11 w-full rounded-md border bg-white px-3.5 text-[14px] text-stone-900 placeholder:text-stone-400 transition-colors focus:outline-none focus:ring-1 ${
                          fieldErrors.fullName
                            ? "border-red-400 focus:border-red-500 focus:ring-red-500"
                            : "border-stone-300 focus:border-stone-900 focus:ring-stone-900"
                        }`}
                      />
                      {fieldErrors.fullName && (
                        <p id="fullName-error" className="mt-1 text-xs text-red-600">
                          {fieldErrors.fullName}
                        </p>
                      )}
                    </div>
                  )}

                  {mode === "signup" && (
                    <div>
                      <label
                        htmlFor="inviteCode"
                        className="block font-sans text-[12.5px] font-medium text-stone-700 mb-1"
                      >
                        Invite code <span className="font-normal text-stone-500">(needed during the beta)</span>
                      </label>
                      <input
                        id="inviteCode"
                        type="text"
                        autoComplete="off"
                        spellCheck={false}
                        maxLength={64}
                        value={inviteCode}
                        onChange={(e) => {
                          setInviteCode(e.target.value);
                          if (fieldErrors.inviteCode) {
                            setFieldErrors((prev) => ({ ...prev, inviteCode: "" }));
                          }
                        }}
                        aria-invalid={Boolean(fieldErrors.inviteCode)}
                        aria-describedby={fieldErrors.inviteCode ? "inviteCode-error" : undefined}
                        className={`h-11 w-full rounded-md border bg-white px-3.5 text-[14px] text-stone-900 placeholder:text-stone-400 transition-colors focus:outline-none focus:ring-1 ${
                          fieldErrors.inviteCode
                            ? "border-red-400 focus:border-red-500 focus:ring-red-500"
                            : "border-stone-300 focus:border-stone-900 focus:ring-stone-900"
                        }`}
                      />
                      {fieldErrors.inviteCode && (
                        <p id="inviteCode-error" className="mt-1 text-xs text-red-600">
                          {fieldErrors.inviteCode}
                        </p>
                      )}
                    </div>
                  )}

                  <div>
                    <label
                      htmlFor="email"
                      className="block font-sans text-[12.5px] font-medium text-stone-700 mb-1"
                    >
                      Email address
                    </label>
                    <input
                      id="email"
                      type="email"
                      autoComplete="email"
                      value={email}
                      onChange={(e) => {
                        setEmail(e.target.value);
                        if (fieldErrors.email) {
                          setFieldErrors((prev) => ({ ...prev, email: "" }));
                        }
                      }}
                      placeholder="counsel@example.com"
                      aria-invalid={Boolean(fieldErrors.email)}
                      aria-describedby={fieldErrors.email ? "email-error" : undefined}
                      className={`h-11 w-full rounded-md border bg-white px-3.5 text-[14px] text-stone-900 placeholder:text-stone-400 transition-colors focus:outline-none focus:ring-1 ${
                        fieldErrors.email
                          ? "border-red-400 focus:border-red-500 focus:ring-red-500"
                          : "border-stone-300 focus:border-stone-900 focus:ring-stone-900"
                      }`}
                    />
                    {fieldErrors.email && (
                      <p id="email-error" className="mt-1 text-xs text-red-600">
                        {fieldErrors.email}
                      </p>
                    )}
                  </div>

                  <div>
                    <div className="flex items-center justify-between mb-1">
                      <label
                        htmlFor="password"
                        className="block font-sans text-[12.5px] font-medium text-stone-700"
                      >
                        Password
                      </label>
                      {mode === "login" && (
                        <Link
                          href="/forgot-password"
                          className="text-[12px] text-stone-500 hover:text-stone-900 underline transition-colors"
                        >
                          Forgot password?
                        </Link>
                      )}
                    </div>

                    <div className="relative">
                      <input
                        id="password"
                        type={showPassword ? "text" : "password"}
                        autoComplete={mode === "login" ? "current-password" : "new-password"}
                        value={password}
                        onChange={(e) => {
                          setPassword(e.target.value);
                          if (fieldErrors.password) {
                            setFieldErrors((prev) => ({ ...prev, password: "" }));
                          }
                        }}
                        placeholder="••••••••••••"
                        aria-invalid={Boolean(fieldErrors.password)}
                        aria-describedby={
                          fieldErrors.password
                            ? "password-error"
                            : undefined
                        }
                        className={`h-11 w-full rounded-md border bg-white px-3.5 pr-10 text-[14px] text-stone-900 placeholder:text-stone-400 transition-colors focus:outline-none focus:ring-1 ${
                          fieldErrors.password
                            ? "border-red-400 focus:border-red-500 focus:ring-red-500"
                            : "border-stone-300 focus:border-stone-900 focus:ring-stone-900"
                        }`}
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword(!showPassword)}
                        aria-label={showPassword ? "Hide password" : "Show password"}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-stone-400 hover:text-stone-700 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-stone-900 rounded p-1"
                      >
                        {showPassword ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                      </button>
                    </div>

                    {fieldErrors.password && (
                      <p id="password-error" className="mt-1 text-xs text-red-600">
                        {fieldErrors.password}
                      </p>
                    )}
                  </div>

                  {mode === "login" ? (
                    <div className="flex items-center gap-2 pt-1">
                      <input
                        id="remember_me"
                        type="checkbox"
                        checked={rememberMe}
                        onChange={(e) => setRememberMe(e.target.checked)}
                        className="size-4 rounded border-stone-300 text-stone-900 focus:ring-stone-900"
                      />
                      <label htmlFor="remember_me" className="text-xs text-stone-600 select-none">
                        Remember this session (14-day sliding expiration)
                      </label>
                    </div>
                  ) : (
                    <div className="pt-1">
                      <div className="flex items-start gap-2">
                        <input
                          id="terms"
                          type="checkbox"
                          checked={agreedToTerms}
                          onChange={(e) => {
                            setAgreedToTerms(e.target.checked);
                            if (fieldErrors.terms) {
                              setFieldErrors((prev) => ({ ...prev, terms: "" }));
                            }
                          }}
                          aria-invalid={Boolean(fieldErrors.terms)}
                          aria-describedby={fieldErrors.terms ? "terms-error" : undefined}
                          className="size-4 mt-0.5 rounded border-stone-300 text-stone-900 focus:ring-stone-900"
                        />
                        <label htmlFor="terms" className="text-[11.5px] leading-snug text-stone-600 select-none">
                          I understand Aeqi is an educational student project and not legal advice. I agree to the{" "}
                          <Link href="/terms" target="_blank" className="underline hover:text-stone-900">
                            Terms of Service
                          </Link>{" "}
                          and{" "}
                          <Link href="/privacy" target="_blank" className="underline hover:text-stone-900">
                            Privacy Policy
                          </Link>
                          .
                        </label>
                      </div>
                      {fieldErrors.terms && (
                        <p id="terms-error" className="mt-1 text-xs text-red-600 pl-6">
                          {fieldErrors.terms}
                        </p>
                      )}
                    </div>
                  )}

                  <button
                    type="submit"
                    disabled={Boolean(isLoading || (retryAfterSeconds && retryAfterSeconds > 0))}
                    className="flex h-11 w-full items-center justify-center gap-2 rounded-md bg-stone-900 px-4 font-mono text-[13px] uppercase tracking-wider text-white shadow-xs transition-all hover:bg-stone-800 active:translate-y-[0.5px] cursor-pointer disabled:opacity-50 disabled:pointer-events-none"
                  >
                    {isLoading && <Loader2 className="size-4 animate-spin" />}
                    <span>
                      {isLoading
                        ? mode === "login"
                          ? "Signing in..."
                          : "Creating account..."
                        : retryAfterSeconds && retryAfterSeconds > 0
                        ? `Locked (${retryAfterSeconds}s)`
                        : mode === "login"
                        ? "Sign in"
                        : "Create account"}
                    </span>
                  </button>
                </form>
              </div>
            )}
          </div>
        </div>

        {/* Bottom Legal Notice */}
        <div className="shrink-0 text-center text-[11px] text-stone-400 py-1.5">
          Aeqi is an educational student project. Flags items for human review.
        </div>
      </div>

      {/* ────────────────────────────────────────────────────────── */}
      {/* RIGHT PANEL: ISOMETRIC ANIMATION & ENTERPRISE TRUST       */}
      {/* ────────────────────────────────────────────────────────── */}
      <div className="hidden lg:flex lg:w-[52%] xl:w-[55%] h-full relative flex-col justify-between overflow-hidden border-t lg:border-t-0 lg:border-l border-stone-200 bg-[#eaf2fd]">
        {/* Subtle Technical Blueprint Background Grid */}
        <div
          className="absolute inset-0 pointer-events-none"
          style={{
            backgroundColor: "#eaf2fd",
            backgroundImage: `
              radial-gradient(circle at 50% 50%, rgba(255, 255, 255, 0.85) 0%, rgba(219, 234, 254, 0.45) 60%, rgba(191, 219, 254, 0.75) 100%),
              linear-gradient(to right, rgba(255, 255, 255, 0.55) 1px, transparent 1px),
              linear-gradient(to bottom, rgba(255, 255, 255, 0.55) 1px, transparent 1px)
            `,
            backgroundSize: "100% 100%, 80px 80px, 80px 80px",
            backgroundPosition: "center center, center center, center center",
          }}
        />

        {/* Center: Hero Isometric Drawing */}
        <div className="relative z-10 flex flex-1 items-center justify-center p-4 sm:p-6 min-h-0 overflow-visible">
          <div className="w-full max-w-[680px] flex items-center justify-center overflow-visible">
            <HeroIsometricDrawing zoom={1} hideBorder={true} />
          </div>
        </div>

        {
        // HIDDEN: bring back when Aeqi has real customers whose logos it may show.
        // {/* Bottom: Trusted By Teams At with Partner Logos */}
        // <div className="relative z-10 border-t border-blue-200/60 bg-white/60 backdrop-blur-md px-6 py-3.5 sm:px-8 shrink-0">
        //   <h2 className="font-mono text-[10.5px] uppercase tracking-[1.4px] text-stone-600 font-semibold text-center mb-2.5">
        //     Trusted by teams at
        //   </h2>
        //   <div className="grid grid-cols-6 items-center justify-items-center gap-3 sm:gap-6 w-full max-w-[620px] mx-auto opacity-85 hover:opacity-100 transition-opacity">
        //     {TRUSTED_COMPANIES.map((company) => (
        //       <div
        //         key={company.name}
        //         className="relative flex items-center justify-center grayscale hover:grayscale-0 transition-all duration-200 hover:scale-105 w-full h-8"
        //       >
        //         <Image
        //           src={company.logo}
        //           alt={company.name}
        //           width={90}
        //           height={company.height}
        //           className="max-h-4.5 sm:max-h-5 max-w-full w-auto object-contain"
        //         />
        //       </div>
        //     ))}
        //   </div>
        // </div>
        }
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center bg-[#fafaf9]">
          <Loader2 className="size-6 animate-spin text-stone-600" />
        </div>
      }
    >
      <AuthForm />
    </Suspense>
  );
}
