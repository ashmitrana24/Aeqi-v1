"use client";

import React from "react";
import { CornerDots } from "./Icons";
import { DeploymentIsometricDrawing } from "./SecurityIsometricDrawings";
// For the hidden certification row below:
// import { ShieldCheckIcon } from "./Icons";
// import { ComplianceSealsIsometricDrawing } from "./SecurityIsometricDrawings";
import { ScrollHighlight } from "./ScrollHighlight";

export function SecuritySection() {
  return (
    <section className="hue-apricot flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]">
      {/* Side gutter left */}
      <div className="hidden h-full bg-(--hue-wash) md:block" />

      {/* Main Content Container */}
      <div className="flex w-full flex-col gap-px bg-stone-200">
        {/* Top Header Card (Screenshot 3) */}
        <div className="relative flex w-full flex-col items-center justify-center gap-5 bg-(--hue-wash) px-6 py-14 text-center md:px-12 md:py-20">
          <CornerDots />

          {/* Badge: ● SECURITY with amber dot */}
          <div className="flex w-fit items-center gap-2 rounded-xs border border-stone-300 bg-stone-50 px-2.5 py-0.5 text-stone-700 shadow-2xs">
            <div aria-hidden="true" className="size-2 rounded-full bg-amber-500" />
            <p className="font-mono text-[11px] uppercase tracking-wider font-medium">
              SECURITY
            </p>
          </div>

          {/* Headline with amber highlight pill */}
          <h2 className="max-w-2xl font-sans text-[32px] sm:text-[42px] lg:text-[48px] font-normal leading-[1.14] tracking-[-0.025em] text-stone-900">
            <ScrollHighlight bgClassName="bg-[#fed7aa]/80" borderClassName="border border-amber-300/70">
              Built-in
            </ScrollHighlight>{" "}
            security for your contracts.
          </h2>
        </div>

        {/* Row 1: Left Diagram + Right Description (Screenshot 3) */}
        <div className="grid grid-cols-1 gap-px bg-stone-200 md:grid-cols-2">
          {/* Left: Deployment Architecture Isometric Diagram */}
          <div className="relative flex min-h-[380px] lg:min-h-[440px] flex-col justify-stretch bg-stone-50 p-4">
            <DeploymentIsometricDrawing />
          </div>

          {/* Right: how contracts are kept apart */}
          <div className="relative flex flex-col justify-center gap-5 bg-stone-50 p-8 md:p-12 lg:p-16">
            <CornerDots />
            <div className="flex items-center gap-3">
              <div className="flex size-7 items-center justify-center rounded-xs border border-(--hue-line) bg-(--hue-tint) text-(--hue-ink) shadow-2xs">
                <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.25" className="size-4">
                  <rect x="2" y="2" width="12" height="5" rx="1" />
                  <rect x="2" y="9" width="12" height="5" rx="1" />
                  <circle cx="4.5" cy="4.5" r="0.75" fill="currentColor" />
                  <circle cx="4.5" cy="11.5" r="0.75" fill="currentColor" />
                </svg>
              </div>
              <h3 className="font-sans text-[20px] md:text-[24px] font-medium text-stone-900 tracking-[-0.01em]">
                Every contract kept apart
              </h3>
            </div>
            <p className="max-w-md text-[15px] md:text-[16px] leading-relaxed text-stone-600 font-light">
              <span className="font-medium text-stone-900">
                Only your account can open your files.
              </span>{" "}
              Passwords are stored as Argon2id hashes, and Word files are
              converted in a separate container with no internet access. You
              can delete a contract, or your whole account, at any time.
            </p>
          </div>
        </div>

        {
        // HIDDEN: bring back only once Aeqi holds these certifications.
        // {/* Row 2: Left Description + Right Compliance Diagram (Screenshot 2) */}
        // <div className="grid grid-cols-1 gap-px bg-stone-200 md:grid-cols-2">
        //   {/* Left: SOC 2, HIPAA, & GDPR description */}
        //   <div className="relative flex flex-col justify-center gap-5 bg-stone-50 p-8 md:p-12 lg:p-16 order-2 md:order-1">
        //     <CornerDots />
        //     <div className="flex items-center gap-3">
        //       <div className="flex size-7 items-center justify-center rounded-xs border border-stone-300 bg-stone-100 text-stone-700 shadow-2xs">
        //         <ShieldCheckIcon className="size-4" />
        //       </div>
        //       <h3 className="font-sans text-[20px] md:text-[24px] font-medium text-stone-900 tracking-[-0.01em]">
        //         SOC 2, HIPAA, &amp; GDPR
        //       </h3>
        //     </div>
        //     {/* Matching exact 17 words */}
        //     <p className="max-w-md text-[15px] md:text-[16px] leading-relaxed text-stone-600 font-light">
        //       <span className="font-medium text-stone-900">
        //         Built for regulated industries.
        //       </span>{" "}
        //       Certified with regular third-party penetration testing, and trusted
        //       by F500s in every industry.
        //     </p>
        //   </div>
        //
        //   {/* Right: Regulatory Compliance Seals Isometric Diagram */}
        //   <div className="relative flex min-h-[380px] lg:min-h-[440px] flex-col justify-stretch bg-stone-50 p-4 order-1 md:order-2">
        //     <ComplianceSealsIsometricDrawing />
        //   </div>
        // </div>
        }

      </div>

      {/* Side gutter right */}
      <div className="relative hidden h-full overflow-x-clip bg-(--hue-wash) md:block">
        {/* Rotated section marker in the right gutter line (Screenshot 3) */}
        <p className="absolute top-16 right-4 -rotate-90 font-mono text-[11px] uppercase tracking-widest text-stone-600 select-none">
          ( <span className="text-(--hue-ink) font-medium">03</span> / 03 )
        </p>
      </div>
    </section>
  );
}
