"use client";

import React, { useEffect, useRef, useState } from "react";
import Image from "next/image";
import { CornerDots } from "./Icons";
import { ScrollHighlight } from "./ScrollHighlight";

interface Testimonial {
  id: string;
  name: string;
  role: string;
  avatar: string;
  quote: string;
  logo: string;
  logoWidth: number;
  logoHeight: number;
}

const TESTIMONIALS: Testimonial[] = [
  {
    id: "brex",
    name: "Thomas Dohmke",
    role: "CEO, BREX FINANCIAL",
    avatar: "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=120&h=120&fit=crop&crop=face",
    quote:
      "Aeqi's forensic parsing and clause extraction give us deep visibility into institutional vendor agreements. Issues that took legal counsel days to flag are highlighted in minutes.",
    logo: "/images/companies/brex.svg",
    logoWidth: 84,
    logoHeight: 22,
  },
  {
    id: "upstart",
    name: "Jessica Chen",
    role: "VP OF PRODUCT, UPSTART",
    avatar: "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=120&h=120&fit=crop&crop=face",
    quote:
      "Integrating Aeqi into our agreement pipeline eliminated blind spots. The OCR accuracy, cross-clause contradiction checks, and deterministic risk scoring are unmatched.",
    logo: "/images/companies/upstart.svg",
    logoWidth: 86,
    logoHeight: 22,
  },
  {
    id: "first-american",
    name: "Marcus Vance",
    role: "HEAD OF ENGINEERING, FIRST AMERICAN",
    avatar: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=120&h=120&fit=crop&crop=face",
    quote:
      "We benchmarked every document AI engine. Aeqi gave us real confidence with zero hallucinated risk scores and exact bounding-box citations for every flag.",
    logo: "/images/companies/first-american-new.png",
    logoWidth: 104,
    logoHeight: 22,
  },
  {
    id: "mercury",
    name: "Elena Rostova",
    role: "CHIEF COMPLIANCE OFFICER, MERCURY",
    avatar: "https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=120&h=120&fit=crop&crop=face",
    quote:
      "The ability to run local inference or air-gapped models gives us complete regulatory peace of mind. We maintain absolute custody of our confidential documents.",
    logo: "/images/companies/mercury.svg",
    logoWidth: 92,
    logoHeight: 24,
  },
  {
    id: "amgen",
    name: "Dr. Samuel K.",
    role: "DIRECTOR OF LEGAL INFORMATICS, AMGEN",
    avatar: "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=120&h=120&fit=crop&crop=face",
    quote:
      "In high-stakes pharmaceutical licensing, ambiguous indemnity and hidden liability terms are catastrophic. Aeqi surfaces the exact subtle changes that human reviewers miss.",
    logo: "/images/companies/amgen.svg",
    logoWidth: 80,
    logoHeight: 24,
  },
  {
    id: "checkr",
    name: "Adam Litton",
    role: "STAFF SOFTWARE ENGINEER, CHECKR",
    avatar: "https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=120&h=120&fit=crop&crop=face",
    quote:
      "Aeqi eliminates the catastrophic legal cost of contract fraud, tampering, unauthorized edits, and more. We're able to focus on innovating on our core agreements, instead of manually auditing clauses.",
    logo: "/images/companies/checkr.svg",
    logoWidth: 88,
    logoHeight: 24,
  },
];

export function CustomerStoriesSection() {
  const containerRef = useRef<HTMLDivElement>(null);
  const [reducedMotion] = useState(() => {
    if (typeof window !== "undefined") {
      return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    }
    return false;
  });
  const [isVisible, setIsVisible] = useState(reducedMotion);

  useEffect(() => {
    if (reducedMotion) return;

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) {
          setIsVisible(true);
          observer.disconnect();
        }
      },
      { threshold: 0.15 }
    );

    if (containerRef.current) {
      observer.observe(containerRef.current);
    }

    return () => observer.disconnect();
  }, [reducedMotion]);

  return (
    <section className="flex w-full gap-px bg-stone-950 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr] text-stone-100">
      {/* Side gutter left */}
      <div className="hidden h-full bg-[#141210] md:block" />

      {/* Main Content Container (Dark Mode) */}
      <div className="flex w-full flex-col gap-px bg-[#262422]">
        {/* Top Header Card */}
        <div className="relative grid grid-cols-1 md:grid-cols-[1fr_auto] items-stretch gap-6 bg-[#141210] p-8 md:p-12 lg:p-16">
          <CornerDots />

          {/* Rotated section marker */}
          <div className="absolute top-6 right-6 hidden md:block">
            <p className="font-mono text-[11px] uppercase tracking-widest text-stone-500">
              ( <span className="text-stone-300 font-medium">03</span> / 04 )
            </p>
          </div>

          <div className="max-w-2xl">
            <span className="font-mono text-[12px] uppercase tracking-[0.14em] text-teal-400 font-medium mb-3 block">
              {"// ENTERPRISE IMPACT & CASE STUDIES"}
            </span>
            <h2 className="text-3xl sm:text-4xl lg:text-[42px] font-normal tracking-tight text-white leading-tight">
              Powering rigorous contract forensic audits across{" "}
              <ScrollHighlight
                bgClassName="bg-teal-950/80"
                borderClassName="border border-teal-500/30"
                className="text-teal-200"
              >
                regulated industries
              </ScrollHighlight>
            </h2>
            <p className="mt-4 text-stone-400 text-base leading-relaxed">
              Legal, compliance, and procurement engineering teams rely on Aeqi to
              safeguard critical corporate agreements.
            </p>
          </div>

          {/* Live Metric Display Box */}
          <div className="relative flex flex-col justify-center border border-stone-800 bg-[#1c1a18] p-6 rounded-xs md:w-[260px]">
            <span className="font-mono text-[10.5px] uppercase tracking-wider text-stone-400 mb-1">
              AVERAGE AUDIT TIME
            </span>
            <div className="flex items-baseline gap-2">
              <span className="text-4xl font-light text-white tracking-tight">4.2s</span>
              <span className="font-mono text-xs text-teal-400 font-medium">/ 40-PAGE DOC</span>
            </div>
            <div className="mt-3 pt-3 border-t border-stone-800 text-[11px] text-stone-400 flex items-center gap-1.5">
              <span className="size-2 rounded-full bg-teal-500 animate-pulse" />
              <span>Real-time local extraction</span>
            </div>
          </div>
        </div>

        {/* 2 Rows x 3 Columns Testimonials Grid (6 Cards) */}
        <div ref={containerRef} className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-px bg-[#262422]">
          {TESTIMONIALS.map((item, idx) => (
            <div
              key={item.id}
              className="testimonial-card group relative flex min-h-[380px] flex-col justify-between bg-[#141210] p-6 text-stone-100 transition-all duration-300 ease-out hover:-translate-y-1 hover:bg-[#181614] hover:shadow-xl cursor-pointer"
              style={{
                opacity: isVisible || reducedMotion ? 1 : 0,
                transform: isVisible || reducedMotion ? "translateY(0)" : "translateY(20px)",
                transition: reducedMotion
                  ? "none"
                  : `opacity 0.55s ease-out ${idx * 0.08}s, transform 0.55s ease-out ${idx * 0.08}s`,
              }}
            >
              <CornerDots />

              {/* Header: Author Info + READ MORE pill */}
              <div className="flex items-center justify-between gap-3 mb-4">
                <div className="flex items-center gap-3">
                  <div className="relative size-10 overflow-hidden rounded-full border border-stone-700/60 bg-stone-800 shrink-0">
                    <img
                      src={item.avatar}
                      alt={item.name}
                      className="size-full object-cover"
                    />
                  </div>
                  <div className="flex flex-col">
                    <span className="font-sans text-[14.5px] font-medium text-stone-100">
                      {item.name}
                    </span>
                    <span className="font-mono text-[10px] uppercase tracking-wider text-stone-400">
                      {item.role}
                    </span>
                  </div>
                </div>

                {/* READ MORE Button on Hover */}
                <span className="rounded-xs border border-stone-700/80 bg-stone-900/90 px-3 py-1 font-mono text-[10px] uppercase tracking-[0.14em] text-stone-300 transition-all duration-300 opacity-0 group-hover:opacity-100 group-hover:border-stone-500 group-hover:bg-stone-800 group-hover:text-white">
                  READ MORE
                </span>
              </div>

              {/* Inner Card Box: Turns into rich teal #04332f on hover */}
              <div className="flex flex-1 flex-col justify-between rounded-xs p-6 transition-all duration-300 ease-out bg-transparent group-hover:bg-[#04332f] group-hover:shadow-lg">
                {/* Quote Text */}
                <p className="text-[14px] leading-relaxed font-light text-stone-300 transition-colors duration-300 group-hover:text-teal-50">
                  {item.quote}
                </p>

                {/* Company Logo at Bottom */}
                <div className="pt-6 flex items-center h-10">
                  <Image
                    src={item.logo}
                    alt={item.name}
                    width={140}
                    height={28}
                    className="h-6 w-auto max-w-[130px] object-contain brightness-0 invert opacity-75 transition-opacity duration-300 group-hover:opacity-100"
                  />
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Side gutter right */}
      <div className="hidden h-full bg-[#141210] md:block" />
    </section>
  );
}
