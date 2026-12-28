"use client";

import React, { useState } from "react";
import {
  CornerDots,
  ForkIcon,
  SpeedGaugeIcon,
  LayersIcon,
  TargetIcon,
} from "./Icons";
import { ApiSchematicDrawing } from "./ApiSchematicDrawing";
import { ScrollHighlight } from "./ScrollHighlight";
import { REDLINE_ANIMATION_DURATION } from "./RedlineIsometricScan";
import { RISK_ANIMATION_DURATION } from "./RiskIsometricScan";
import { INTEGRITY_ANIMATION_DURATION } from "./IntegrityIsometricScan";

interface Capability {
  title: string;
  description: string;
  icon: "fork" | "speed" | "layers" | "target";
}

interface ApiItem {
  id: string;
  endpoint: string;
  description: string;
  capabilities: Capability[];
}

const API_ITEMS: ApiItem[] = [
  {
    id: "01",
    endpoint: "/verify",
    description: "Find places where a contract contradicts itself.",
    capabilities: [
      {
        title: "Amounts in words and figures",
        description:
          "Flags a sum or period that is written one way in words and another way in figures.",
        icon: "target",
      },
      {
        title: "Dates that clash",
        description:
          "Flags an end date before the start, conflicting start dates and a term that does not fit its dates.",
        icon: "speed",
      },
      {
        title: "Numbering and references",
        description:
          "Finds skipped clause numbers and references to clauses that do not exist.",
        icon: "layers",
      },
      {
        title: "Party names",
        description:
          "Points out party names that change or appear without being defined.",
        icon: "fork",
      },
      {
        title: "Evidence on the page",
        description:
          "Highlights the affected text on the contract page, so you can judge it yourself.",
        icon: "target",
      },
    ],
  },
  {
    id: "02",
    endpoint: "/audit",
    description: "Look for signs that a file was changed.",
    capabilities: [
      {
        title: "Hidden text",
        description:
          "Finds white, tiny, transparent, covered and off-page text.",
        icon: "layers",
      },
      {
        title: "Later edits",
        description:
          "Shows changes saved into a PDF after it was first created.",
        icon: "fork",
      },
      {
        title: "Scripts and overlays",
        description:
          "Reports embedded scripts, launch actions and boxes that cover the page.",
        icon: "target",
      },
      {
        title: "PDF and Word files",
        description:
          "Accepts both. A Word file is converted to PDF first, and its tracked changes are reported.",
        icon: "speed",
      },
    ],
  },
  {
    id: "03",
    endpoint: "/redline",
    description: "Compare two versions of a contract.",
    capabilities: [
      {
        title: "Changes that matter",
        description:
          "Separates changed amounts, dates, parties and duties from changes in formatting.",
        icon: "target",
      },
      {
        title: "Matched clause by clause",
        description:
          "Lines up clauses even when their numbers have moved.",
        icon: "layers",
      },
      {
        title: "Added and removed clauses",
        description:
          "Lists every clause that appears in only one of the two versions.",
        icon: "fork",
      },
      {
        title: "New and resolved findings",
        description:
          "Shows which problems the new version fixes and which it introduces.",
        icon: "speed",
      },
    ],
  },
  {
    id: "04",
    endpoint: "/risk",
    description: "Score a contract and show the reasons.",
    capabilities: [
      {
        title: "Integrity score",
        description:
          "Rises with signs of tampering and contradictions. Every point comes from a finding you can open.",
        icon: "speed",
      },
      {
        title: "Clause risk score",
        description:
          "A separate score for terms worth a closer look, such as no liability limit or automatic renewal.",
        icon: "layers",
      },
      {
        title: "Same file, same score",
        description:
          "Fixed rules set both scores, so the result does not change from one run to the next.",
        icon: "fork",
      },
    ],
  },
  {
    id: "05",
    endpoint: "/integrity",
    description: "Check digital signatures and keep a record.",
    capabilities: [
      {
        title: "Digital signature check",
        description:
          "Tests whether the signed content still matches its signature. It does not confirm who signed.",
        icon: "target",
      },
      {
        title: "Changes after signing",
        description:
          "Reports content that was added or altered after the signature.",
        icon: "fork",
      },
      {
        title: "File fingerprint",
        description:
          "Records the SHA-256 fingerprint, so you can tell later whether you hold the same file.",
        icon: "layers",
      },
      {
        title: "PDF report",
        description:
          "Explains each finding in plain English and lists what was not checked.",
        icon: "speed",
      },
    ],
  },
];

function CapabilityIcon({ icon }: { icon: Capability["icon"] }) {
  switch (icon) {
    case "fork":
      return <ForkIcon className="size-3.5 text-(--hue-ink)" />;
    case "speed":
      return <SpeedGaugeIcon className="size-3.5 text-(--hue-ink)" />;
    case "layers":
      return <LayersIcon className="size-3.5 text-(--hue-ink)" />;
    case "target":
      return <TargetIcon className="size-3.5 text-(--hue-ink)" />;
    default:
      return <ForkIcon className="size-3.5 text-(--hue-ink)" />;
  }
}

export function ApiShowcaseSection() {
  const [activeId, setActiveId] = useState<string>("01");
  const [selectedId, setSelectedId] = useState<string>("01");
  const [animKey, setAnimKey] = useState<number>(0);
  const [isTransitioning, setIsTransitioning] = useState<boolean>(false);
  const transitionTimerRef = React.useRef<NodeJS.Timeout | null>(null);
  const selectedIdRef = React.useRef<string>("01");

  React.useEffect(() => {
    selectedIdRef.current = selectedId;
  }, [selectedId]);

  const activeItem = API_ITEMS.find((item) => item.id === activeId) || API_ITEMS[0];

  const changeTab = React.useCallback((nextId: string) => {
    if (transitionTimerRef.current) clearTimeout(transitionTimerRef.current);
    setSelectedId(nextId);
    setIsTransitioning(true);

    transitionTimerRef.current = setTimeout(() => {
      setActiveId(nextId);
      setAnimKey((k) => k + 1);
      requestAnimationFrame(() => {
        setIsTransitioning(false);
      });
    }, 180);
  }, []);

  const handleNext = React.useCallback(() => {
    const currentIndex = API_ITEMS.findIndex((item) => item.id === selectedIdRef.current);
    const nextIndex = (currentIndex + 1) % API_ITEMS.length;
    changeTab(API_ITEMS[nextIndex].id);
  }, [changeTab]);

  const handleSelect = (id: string) => {
    if (id === selectedId) return;
    changeTab(id);
  };

  React.useEffect(() => {
    return () => {
      if (transitionTimerRef.current) clearTimeout(transitionTimerRef.current);
    };
  }, []);

  return (
    <section id="how-it-works" className="hue-sky scroll-mt-20 flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]">
      {/* Side gutter left */}
      <div className="relative hidden h-full bg-stone-50 md:block">
        {/* Rotated section marker in the left gutter column */}
        <p className="absolute top-16 right-4 -rotate-90 font-mono text-[11px] uppercase tracking-widest text-stone-600 select-none">
          ( <span className="text-(--hue-ink) font-medium">01</span> / 03 )
        </p>
      </div>

      {/* Main Content Container */}
      <div className="flex w-full flex-col gap-px bg-stone-200">
        {/* Top Header Card */}
        <div className="relative flex w-full flex-col gap-5 bg-(--hue-wash) px-6 pt-10 pb-8 md:px-12 md:pb-12 lg:gap-8 lg:pt-16">
          <CornerDots />

          {/* Badge: ● CHECKS */}
          <div className="flex w-fit items-center gap-2 rounded-xs border border-stone-300 bg-stone-50 px-2.5 py-0.5 text-stone-700 shadow-2xs">
            <div aria-hidden="true" className="size-2 rounded-full bg-blue-500" />
            <p className="font-mono text-[11px] uppercase tracking-wider font-medium">
              CHECKS
            </p>
          </div>

          {/* Headline */}
          <h2 className="font-sans text-[26px] sm:text-[34px] lg:text-[42px] font-normal leading-[1.18] tracking-[-0.025em] text-stone-800 max-w-4xl">
            <ScrollHighlight bgClassName="bg-[#dbeafe]" borderClassName="border border-blue-200/60">
              Forensic checks
            </ScrollHighlight>{" "}
            for the contracts you are about to sign.{" "}
            <span className="text-stone-600 font-light">
              Aeqi shows the evidence. You decide.
            </span>
          </h2>
        </div>

        {/* 3-Column API Workbench matching Screenshot 1 */}
        <div className="grid grid-cols-1 gap-px bg-stone-200 lg:grid-cols-[280px_1fr_340px] xl:grid-cols-[300px_1fr_360px] min-h-[560px]">
          {/* Column 1: API Endpoint Selector Tabs */}
          <div className="flex flex-col gap-px bg-stone-200">
            {API_ITEMS.map((item) => {
              const isSelected = item.id === selectedId;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleSelect(item.id)}
                  className={`group relative flex flex-1 flex-col justify-center p-6 text-left transition-colors cursor-pointer ${
                    isSelected ? "bg-(--hue-tint)" : "bg-stone-50 hover:bg-(--hue-wash)"
                  }`}
                >
                  <CornerDots />

                  {/* Active Progress Indicator Bar */}
                  {isSelected && (
                    <div className="absolute top-0 left-0 right-0 h-[2.5px] bg-(--hue-line) overflow-hidden">
                      <div
                        key={`prog-${animKey}-${item.id}`}
                        className="h-full bg-blue-03"
                        style={{
                          animation: `apiProgress ${
                            item.endpoint === "/redline"
                              ? REDLINE_ANIMATION_DURATION
                              : item.endpoint === "/risk"
                              ? RISK_ANIMATION_DURATION
                              : item.endpoint === "/integrity"
                              ? INTEGRITY_ANIMATION_DURATION
                              : 5
                          }s linear forwards`,
                        }}
                      />
                    </div>
                  )}

                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-mono text-[13px] text-stone-600">
                      [{item.id}]
                    </span>
                  </div>

                  <h3
                    className={`font-mono text-[26px] md:text-[28px] font-normal tracking-tight transition-colors ${
                      isSelected ? "text-(--hue-ink) font-medium" : "text-stone-500 group-hover:text-(--hue-ink)"
                    }`}
                  >
                    {item.endpoint}
                  </h3>

                  <p className="mt-2 font-sans text-[13px] leading-relaxed text-stone-600 font-light">
                    {item.description}
                  </p>
                </button>
              );
            })}
          </div>

          {/* Column 2: Interactive Isometric Forensic Schematic */}
          <div className="relative flex flex-col justify-stretch bg-stone-50 p-3 min-h-[440px] lg:min-h-[540px]">
            <ApiSchematicDrawing
              endpoint={activeItem.endpoint}
              id={activeItem.id}
              isTransitioning={isTransitioning}
              onComplete={handleNext}
            />
          </div>

          {/* Column 3: Capabilities List matching Screenshot 1 */}
          <div className="relative flex flex-col bg-stone-50 p-6 md:p-8">
            <CornerDots />

            {/* Header: [CAPABILITIES] */}
            <div className="mb-6 flex items-center justify-between border-b border-stone-200 pb-3">
              <span className="font-mono text-[11px] uppercase tracking-[0.12em] text-stone-600 font-medium">
                [CAPABILITIES]
              </span>
              <span
                className={`font-mono text-[10px] text-stone-500 uppercase transition-opacity duration-200 ${
                  isTransitioning ? "opacity-0" : "opacity-100"
                }`}
              >
                {activeItem.endpoint}
              </span>
            </div>

            {/* Capabilities Items */}
            <div
              className={`flex flex-col gap-6 transition-all ${
                isTransitioning
                  ? "opacity-0 translate-y-1.5 duration-180 ease-in"
                  : "opacity-100 translate-y-0 duration-300 ease-out"
              }`}
            >
              {activeItem.capabilities.map((cap) => (
                <div key={cap.title} className="flex flex-col gap-1.5">
                  <div className="flex items-center gap-2.5">
                    <div className="flex size-5.5 shrink-0 items-center justify-center rounded-xs border border-(--hue-line) bg-(--hue-tint)">
                      <CapabilityIcon icon={cap.icon} />
                    </div>
                    <h4 className="font-sans text-[14px] font-semibold text-stone-900 tracking-[-0.01em]">
                      {cap.title}
                    </h4>
                  </div>
                  <p className="pl-8 font-sans text-[13px] leading-relaxed text-stone-600 font-light">
                    {cap.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Side gutter right */}
      <div className="hidden h-full bg-stone-50 md:block" />
    </section>
  );
}
