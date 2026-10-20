import React from "react";
import Image from "next/image";
import { CornerDots } from "./Icons";

interface Company {
  name: string;
  logo: string;
  height: number;
}

const COMPANIES: Company[] = [
  { name: "C.H. ROBINSON", logo: "/images/companies/ch-robinson.svg", height: 38 },
  { name: "flatiron", logo: "/images/companies/flatiron.png", height: 32 },
  { name: "Brex", logo: "/images/companies/brex.svg", height: 28 },
  { name: "checkr", logo: "/images/companies/checkr.svg", height: 26 },
  { name: "Square", logo: "/images/companies/square.svg", height: 32 },
  { name: "AMGEN", logo: "/images/companies/amgen.svg", height: 28 },
  { name: "MERCURY", logo: "/images/companies/mercury.svg", height: 36 },
  { name: "Opendoor", logo: "/images/companies/opendoor.svg", height: 30 },
  { name: "FACTSET", logo: "/images/companies/factset.svg", height: 32 },
  { name: "Ironclad", logo: "/images/companies/ironclad.svg", height: 32 },
];

export function TrustedBySection() {
  return (
    <section className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]">
      {/* Side gutter left */}
      <div className="hidden h-full bg-stone-50 md:block" />

      {/* Main Trusted By layout */}
      <div className="grid w-full grid-cols-1 gap-px md:grid-cols-[220px_1fr] lg:grid-cols-[260px_1fr] bg-stone-200">
        {/* Left Label Card spanning full height */}
        <div className="relative flex h-full w-full items-center justify-center gap-3 bg-stone-50 px-6 py-6 md:py-8 lg:py-12">
          <CornerDots />
          <div className="size-2 shrink-0 rounded-full bg-stone-300" />
          <h3 className="font-mono text-[12px] md:text-[13px] uppercase tracking-[0.84px] text-stone-700 font-medium">
            Trusted by leading <span className="whitespace-nowrap">AI teams</span>
          </h3>
        </div>

        {/* Right 2x5 Logo Grid */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-px bg-stone-200">
          {COMPANIES.map((company) => (
            <div
              key={company.name}
              className="group relative flex h-24 items-center justify-center bg-stone-50 px-6 py-4 transition-colors hover:bg-white"
            >
              <CornerDots />
              <div className="relative flex h-full w-full items-center justify-center transition-transform duration-200 group-hover:scale-105">
                <Image
                  src={company.logo}
                  alt={company.name}
                  width={140}
                  height={company.height}
                  className="max-h-8 w-auto object-contain opacity-90 transition-opacity group-hover:opacity-100"
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Side gutter right */}
      <div className="hidden h-full bg-stone-50 md:block" />
    </section>
  );
}
