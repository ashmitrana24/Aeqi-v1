"use client";

import React from "react";
import Link from "next/link";
import { AeqiLogo, GithubIcon } from "./Icons";
// Hidden until Aeqi has its own accounts: import { XTwitterIcon, LinkedInIcon } from "./Icons";

export function Footer() {
  return (
    <footer id="footer" className="flex w-full flex-col bg-stone-50 text-stone-900">
      {/* 3-Column Architectural Grid Container (continues site lines seamlessly) */}
      <div className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]">
        {/* Side gutter left */}
        <div className="hidden h-full bg-stone-50 md:block" />

        {/* Main Content Area */}
        <div className="relative flex w-full flex-col bg-stone-50 px-6 pt-16 sm:px-10 sm:pt-20 lg:px-12 lg:pt-24 pb-12 sm:pb-16">
          {/* Top Grid: Left Brand Column + Right Navigation Columns */}
          <div className="grid grid-cols-1 gap-12 lg:grid-cols-12 lg:gap-8 items-start">
            {/* Left Column: Brand, Tagline, Socials */}
            <div className="flex flex-col lg:col-span-5">
              {/* Brand Logo */}
              <Link href="/" aria-label="Aeqi" className="inline-flex items-center">
                <AeqiLogo
              decorative
              logoClassName="h-8 w-auto"
                  className="text-stone-900"
                />
              </Link>

              {/* Description / Mission Tagline */}
              <p className="mt-4 font-sans text-[14px] leading-relaxed text-stone-600 max-w-[320px]">
                Check a contract before you sign it. Aeqi flags items for human
                review. It is not legal advice.
              </p>

              {/* Social Icons */}
              <div className="mt-5 flex items-center gap-4 text-stone-400">
                <a
                  href="https://github.com/ashmitrana24/Aeqi-v1"
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label="GitHub"
                  className="transition-colors hover:text-stone-900"
                >
                  <GithubIcon className="size-4" />
                </a>
                {
                // HIDDEN until Aeqi has its own accounts. These went to the X and LinkedIn home pages.
                // <a
                //   href="https://twitter.com"
                //   target="_blank"
                //   rel="noopener noreferrer"
                //   aria-label="Twitter / X"
                //   className="transition-colors hover:text-stone-900"
                // >
                //   <XTwitterIcon className="size-4" />
                // </a>
                // <a
                //   href="https://linkedin.com"
                //   target="_blank"
                //   rel="noopener noreferrer"
                //   aria-label="LinkedIn"
                //   className="transition-colors hover:text-stone-900"
                // >
                //   <LinkedInIcon className="size-4" />
                // </a>
                }
              </div>
            </div>

            {/* Right Navigation Columns: PRODUCT, COMPANY, LEGAL */}
            <div className="grid grid-cols-2 gap-8 sm:grid-cols-3 lg:col-span-7 lg:pl-12">
              {/* Column 1: PRODUCT */}
              <div className="flex flex-col gap-3.5">
                <h4 className="font-mono text-[11px] uppercase tracking-widest text-stone-400 font-medium">
                  PRODUCT
                </h4>
                <ul className="flex flex-col gap-2.5 font-sans text-[13.5px] text-stone-600">
                  <li>
                    <Link
                      href="/#how-it-works"
                      className="transition-colors hover:text-stone-950"
                    >
                      How it works
                    </Link>
                  </li>
                  <li>
                    <Link
                      href="/checks"
                      className="transition-colors hover:text-stone-950"
                    >
                      Checks
                    </Link>
                  </li>
                  <li>
                    <Link
                      href="/benchmarks"
                      className="transition-colors hover:text-stone-950"
                    >
                      Benchmarks
                    </Link>
                  </li>
                  <li>
                    <Link
                      href="/pricing"
                      className="transition-colors hover:text-stone-950"
                    >
                      Pricing
                    </Link>
                  </li>
                  <li>
                    <Link
                      href="/pricing#faq"
                      className="transition-colors hover:text-stone-950"
                    >
                      FAQ
                    </Link>
                  </li>
                  <li>
                    <Link
                      href="/docs"
                      className="transition-colors hover:text-stone-950"
                    >
                      Docs
                    </Link>
                  </li>
                </ul>
              </div>

              {/* Column 2: COMPANY */}
              <div className="flex flex-col gap-3.5">
                <h4 className="font-mono text-[11px] uppercase tracking-widest text-stone-400 font-medium">
                  COMPANY
                </h4>
                <ul className="flex flex-col gap-2.5 font-sans text-[13.5px] text-stone-600">
                  <li>
                    <Link
                      href="/about"
                      className="transition-colors hover:text-stone-950"
                    >
                      About
                    </Link>
                  </li>
                  <li>
                    <Link
                      href="/blog"
                      className="transition-colors hover:text-stone-950"
                    >
                      Blog
                    </Link>
                  </li>
                  <li>
                    <Link
                      href="/source"
                      className="transition-colors hover:text-stone-950"
                    >
                      Source code
                    </Link>
                  </li>
                  <li>
                    <a
                      href="https://github.com/ashmitrana24/Aeqi-v1/issues"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="transition-colors hover:text-stone-950"
                    >
                      Contact
                    </a>
                  </li>
                </ul>
              </div>

              {/* Column 3: LEGAL */}
              <div className="flex flex-col gap-3.5">
                <h4 className="font-mono text-[11px] uppercase tracking-widest text-stone-400 font-medium">
                  LEGAL
                </h4>
                <ul className="flex flex-col gap-2.5 font-sans text-[13.5px] text-stone-600">
                  <li>
                    <Link
                      href="/privacy"
                      className="transition-colors hover:text-stone-950"
                    >
                      Privacy Policy
                    </Link>
                  </li>
                  <li>
                    <Link
                      href="/terms"
                      className="transition-colors hover:text-stone-950"
                    >
                      Terms of Service
                    </Link>
                  </li>
                </ul>
              </div>
            </div>
          </div>

          {/* Bottom Bar: Copyright on left, Log In & Get Started on right */}
          <div className="mt-14 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between sm:mt-18">
            <p className="font-sans text-[13.5px] text-stone-500">
              &copy; 2026 Aeqi.
            </p>

            <div className="flex items-center gap-6">
              <Link
                href="/login"
                className="font-sans text-[13.5px] font-medium text-stone-600 transition-colors hover:text-stone-950"
              >
                Log in
              </Link>
              <Link
                href="/signup"
                className="inline-flex items-center gap-1.5 font-sans text-[13.5px] font-semibold text-stone-900 transition-colors hover:text-stone-700 group"
              >
                <span>Get started</span>
                <span className="transition-transform group-hover:translate-x-0.5">
                  &rarr;
                </span>
              </Link>
            </div>
          </div>
        </div>

        {/* Side gutter right */}
        <div className="hidden h-full bg-stone-50 md:block" />
      </div>

      {/* Panoramic Impressionist Countryside Landscape Artwork at Bottom */}
      <div className="relative w-full overflow-hidden select-none bg-stone-50">
        {/* Soft gradient fade overlay so the sky dissolves seamlessly into the stone-50 background */}
        <div
          className="absolute inset-0 z-10 pointer-events-none"
          style={{
            background:
              "linear-gradient(to bottom, #fafaf9 0%, rgba(250, 250, 249, 0.92) 14%, rgba(250, 250, 249, 0.15) 35%, rgba(250, 250, 249, 0) 65%)",
          }}
        />

        <img
          src="/images/footer-landscape.jpg"
          alt="Peaceful rural countryside and orchard landscape"
          className="w-full h-48 sm:h-64 md:h-80 lg:h-96 object-cover object-bottom"
          loading="lazy"
        />
      </div>
    </footer>
  );
}
