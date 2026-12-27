"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { AeqiLogo, ChevronDownIcon, ExternalLinkIcon } from "./Icons";
import { api } from "@/lib/api";
import { isAppOpen } from "@/lib/app-open";

export function Navbar() {
  const [resourcesOpen, setResourcesOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const { data: user } = useQuery({
    queryKey: ["auth", "me"],
    queryFn: () => api.getMe(),
    retry: false,
    enabled: isAppOpen(),
  });

  return (
    <header className="fixed top-0 left-0 right-0 z-50 flex h-16 w-full gap-px bg-stone-200 md:grid md:h-20 md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]">
      {/* Left side grid filler */}
      <div className="hidden h-full w-full bg-stone-50 md:block" />

      {/* Main navigation container */}
      <nav className="relative flex w-full items-center justify-between bg-stone-50 px-4 md:px-8">
        {/* Brand Logo on the Left */}
        <div className="flex items-center shrink-0">
          <Link href="/" aria-label="Aeqi" className="flex items-center">
            <AeqiLogo
              decorative
              animated
              logoClassName="h-7 sm:h-8 w-auto"
              className="text-stone-900"
            />
          </Link>
        </div>

        {/* Desktop Nav Links - Centered in Navbar with larger typography */}
        <div className="hidden absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 items-center gap-8 xl:gap-10 lg:flex">
          <Link
            href="#about"
            className="font-mono text-[14.5px] xl:text-[15px] font-medium uppercase tracking-[1px] text-stone-500 hover:text-stone-900 transition-colors"
          >
            About
          </Link>
          {
          // HIDDEN with the customer stories section: bring both back together.
          // <Link
          //   href="#customers"
          //   className="font-mono text-[14.5px] xl:text-[15px] font-medium uppercase tracking-[1px] text-stone-500 hover:text-stone-900 transition-colors"
          // >
          //   Customers
          // </Link>
          }

          {/* Resources Dropdown */}
          <div
            className="relative"
            onMouseEnter={() => setResourcesOpen(true)}
            onMouseLeave={() => setResourcesOpen(false)}
          >
            <button
              type="button"
              className="flex items-center gap-1.5 font-mono text-[14.5px] xl:text-[15px] font-medium uppercase tracking-[1px] text-stone-500 hover:text-stone-900 transition-colors cursor-pointer"
              onClick={() => setResourcesOpen(!resourcesOpen)}
            >
              Resources
              <ChevronDownIcon
                className={`size-3.5 transition-transform duration-200 ${
                  resourcesOpen ? "rotate-180" : ""
                }`}
              />
            </button>

            {resourcesOpen && (
              <div className="absolute top-full left-1/2 -translate-x-1/2 pt-3 z-50 w-56">
                <div className="flex flex-col gap-px overflow-hidden rounded-md border border-stone-300 bg-stone-200 p-px shadow-xl">
                  {[
                    { name: "Blog", href: "#blog" },
                    { name: "Benchmarks", href: "#benchmarks" },
                    { name: "Agents", href: "#agents" },
                    { name: "Templates", href: "#templates", external: true },
                    { name: "Open source", href: "#open-source" },
                  ].map((item) => (
                    <Link
                      key={item.name}
                      href={item.href}
                      className="flex items-center justify-between bg-stone-50 px-4 py-2.5 font-mono text-[12.5px] uppercase tracking-[0.9px] text-stone-600 hover:bg-stone-100 hover:text-stone-900 transition-colors"
                    >
                      {item.name}
                      {item.external && <ExternalLinkIcon className="size-3" />}
                    </Link>
                  ))}
                </div>
              </div>
            )}
          </div>

          <Link
            href="#pricing"
            className="font-mono text-[14.5px] xl:text-[15px] font-medium uppercase tracking-[1px] text-stone-500 hover:text-stone-900 transition-colors"
          >
            Pricing
          </Link>
          <Link
            href="#docs"
            className="flex items-center gap-1.5 font-mono text-[14.5px] xl:text-[15px] font-medium uppercase tracking-[1px] text-stone-500 hover:text-stone-900 transition-colors"
          >
            Docs
            <ExternalLinkIcon className="size-3" />
          </Link>
        </div>

        {/* Action Button & Mobile Menu Toggle on the Right */}
        <div className="flex items-center gap-3 shrink-0">
          <Link
            href={user ? "/app" : "/login"}
            className="flex h-10 items-center justify-center rounded-md border-x border-t border-b-2 border-stone-600 bg-stone-50 px-4 py-2 font-mono text-[12.5px] uppercase tracking-[0.85px] text-stone-800 shadow-xs transition-all hover:bg-stone-100 hover:text-stone-700 active:translate-y-[1px] active:border-b"
          >
            {user ? "Open app" : "Get started"}
          </Link>

          <button
            type="button"
            aria-label="Toggle menu"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="flex size-9.5 items-center justify-center rounded-md border-x border-t border-b-2 border-stone-600 bg-stone-50 text-stone-800 shadow-xs hover:bg-stone-100 lg:hidden"
          >
            <div className="relative size-4 flex flex-col justify-center gap-1">
              <span
                className={`block h-[1.5px] w-full bg-stone-800 transition-transform ${
                  mobileMenuOpen ? "rotate-45 translate-y-[2.5px]" : ""
                }`}
              />
              <span
                className={`block h-[1.5px] w-full bg-stone-800 transition-transform ${
                  mobileMenuOpen ? "-rotate-45 -translate-y-[2.5px]" : ""
                }`}
              />
            </div>
          </button>
        </div>
      </nav>

      {/* Right side grid filler */}
      <div className="hidden h-full w-full bg-stone-50 md:block" />

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="absolute top-14 left-0 w-full border-b border-stone-300 bg-stone-50 p-6 shadow-xl lg:hidden flex flex-col gap-4 font-mono text-[13px] uppercase tracking-[0.9px]">
          <Link
            href="#about"
            onClick={() => setMobileMenuOpen(false)}
            className="text-stone-600 hover:text-stone-900 py-1"
          >
            About
          </Link>
          {
          // HIDDEN with the customer stories section: bring both back together.
          // <Link
          //   href="#customers"
          //   onClick={() => setMobileMenuOpen(false)}
          //   className="text-stone-600 hover:text-stone-900 py-1"
          // >
          //   Customers
          // </Link>
          }
          <Link
            href="#pricing"
            onClick={() => setMobileMenuOpen(false)}
            className="text-stone-600 hover:text-stone-900 py-1"
          >
            Pricing
          </Link>
          <Link
            href="#docs"
            onClick={() => setMobileMenuOpen(false)}
            className="flex items-center gap-1 text-stone-600 hover:text-stone-900 py-1"
          >
            Docs <ExternalLinkIcon className="size-3" />
          </Link>
        </div>
      )}
    </header>
  );
}
