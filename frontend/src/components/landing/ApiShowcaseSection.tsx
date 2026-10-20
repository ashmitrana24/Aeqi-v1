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
    description: "Extract clause changes and flag unapproved contractual redlines.",
    capabilities: [
      {
        title: "Audit 1,000+ page contracts",
        description:
          "Smart cross-referencing algorithms ensure accurate clause auditing without missing stealth edits or hidden alterations.",
        icon: "layers",
      },
      {
        title: "Detect stealth insertions",
        description:
          "Identify invisible zero-width text, manipulated disclaimers, and altered numbers buried deep within complex agreement exhibits.",
        icon: "fork",
      },
      {
        title: "Exact coordinate evidence",
        description:
          "Dedicated audit model generates pinpoint bounding boxes for every modified character, even re-rendered pixels.",
        icon: "target",
      },
      {
        title: "Real-time pre-signing checks",
        description: "Instant verification checks for active deal closings.",
        icon: "speed",
      },
      {
        title: "Zero false-positive engines",
        description:
          "Multi-layered heuristic classifiers are continuously cross-verified to avoid costly false alarms in high-stakes negotiations.",
        icon: "fork",
      },
    ],
  },
  {
    id: "02",
    endpoint: "/audit",
    description: "Inspect complex legal contracts for suspicious document alterations.",
    capabilities: [
      {
        title: "Tamper detection",
        description:
          "Advanced forensic model detects alterations, manipulated text, forged signatures, and metadata anomalies on every page.",
        icon: "fork",
      },
      {
        title: "Pixel-level inspection",
        description:
          "A hybrid pixel analysis + language forensic pipeline routes suspicious clauses to purpose-built models.",
        icon: "fork",
      },
      {
        title: "Tiered diligence modes",
        description:
          "Toggle between audit modes optimized for speed, diligence, or compliance.",
        icon: "speed",
      },
      {
        title: "Verify every format",
        description:
          "Original PDFs, scans, and signed agreements with OCR layers — all through one API.",
        icon: "layers",
      },
    ],
  },
  {
    id: "03",
    endpoint: "/redline",
    description: "Identify rogue covenants and unauthorized amendment riders.",
    capabilities: [
      {
        title: "Deep multi-version diffing",
        description:
          "High-precision alignment that exposes minute wording shifts across hundreds of executed contract versions.",
        icon: "layers",
      },
      {
        title: "Metadata sanitization check",
        description:
          "Detect discrepancies between visible PDF text and buried revision histories or contradictory creator stamps.",
        icon: "fork",
      },
      {
        title: "Clause boundary protection",
        description:
          "Smart sentence tracking prevents covert modifications from escaping detection between split paragraphs.",
        icon: "target",
      },
      {
        title: "Continuous repo monitoring",
        description:
          "Run automated audit checks across inbound contract repositories to stop forged documents proactively.",
        icon: "speed",
      },
    ],
  },
  {
    id: "04",
    endpoint: "/risk",
    description: "Score contracts for fraud probability.",
    capabilities: [
      {
        title: "Explainable risk scores",
        description:
          "Deploy instant heuristic scoring that assigns confidence ratings to contract legitimacy before legal sign-off.",
        icon: "speed",
      },
      {
        title: "Historical fraud memory",
        description:
          "Pattern retrieval network that compares submitted clauses against known predatory terms and fraudulent formats.",
        icon: "fork",
      },
      {
        title: "Instant suspicious alerts",
        description:
          "Deliver immediate webhook alerts whenever high-risk signature anomalies or unauthorized revisions are discovered.",
        icon: "speed",
      },
    ],
  },
  {
    id: "05",
    endpoint: "/integrity",
    description: "Authenticate digital signatures and prove legal integrity.",
    capabilities: [
      {
        title: "Certificate validation",
        description:
          "Verify PKI cryptographic signatures, seal timestamps, and e-sign audit trails for non-repudiation standards.",
        icon: "target",
      },
      {
        title: "Chain of custody proofs",
        description:
          "Generate tamper-evident cryptographic verification receipts that substantiate legal evidence in litigation proceedings.",
        icon: "fork",
      },
      {
        title: "Court-ready documentation",
        description:
          "Produce structured forensic reports detailing every visual change, timestamp discrepancy, and author footprint.",
        icon: "layers",
      },
      {
        title: "Enterprise compliance ready",
        description:
          "Audit millions of critical commercial agreements while satisfying strict regulatory and evidentiary requirements.",
        icon: "speed",
      },
    ],
  },
];

function CapabilityIcon({ icon }: { icon: Capability["icon"] }) {
  switch (icon) {
    case "fork":
      return <ForkIcon className="size-3.5 text-stone-600" />;
    case "speed":
      return <SpeedGaugeIcon className="size-3.5 text-stone-600" />;
    case "layers":
      return <LayersIcon className="size-3.5 text-stone-600" />;
    case "target":
      return <TargetIcon className="size-3.5 text-stone-600" />;
    default:
      return <ForkIcon className="size-3.5 text-stone-600" />;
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
    <section className="flex w-full gap-px bg-stone-200 md:grid md:grid-cols-[1fr_minmax(0,1152px)_1fr] xl:grid-cols-[1fr_minmax(0,1280px)_1fr]">
      {/* Side gutter left */}
      <div className="relative hidden h-full bg-stone-50 md:block">
        {/* Rotated section marker in the left gutter column */}
        <p className="absolute top-16 right-4 -rotate-90 font-mono text-[11px] uppercase tracking-widest text-stone-400 select-none">
          ( <span className="text-stone-600 font-medium">01</span> / 04 )
        </p>
      </div>

      {/* Main Content Container */}
      <div className="flex w-full flex-col gap-px bg-stone-200">
        {/* Top Header Card */}
        <div className="relative flex w-full flex-col gap-5 bg-stone-50 px-6 pt-10 pb-8 md:px-12 md:pb-12 lg:gap-8 lg:pt-16">
          <CornerDots />

          {/* Badge: ● APIS */}
          <div className="flex w-fit items-center gap-2 rounded-xs border border-stone-300 bg-stone-50 px-2.5 py-0.5 text-stone-700 shadow-2xs">
            <div aria-hidden="true" className="size-2 rounded-full bg-blue-500" />
            <p className="font-mono text-[11px] uppercase tracking-wider font-medium">
              APIS
            </p>
          </div>

          {/* Headline matching exact word count (16 words) */}
          <h2 className="font-sans text-[26px] sm:text-[34px] lg:text-[42px] font-normal leading-[1.18] tracking-[-0.025em] text-stone-800 max-w-4xl">
            The{" "}
            <ScrollHighlight bgClassName="bg-[#dbeafe]" borderClassName="border border-blue-200/60">
              deepest forensic
            </ScrollHighlight>{" "}
            contract verification APIs for your legal pipelines.{" "}
            <span className="text-stone-400 font-light">
              Catching unauthorized edits across every clause.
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
                    isSelected ? "bg-stone-50" : "bg-stone-100 hover:bg-stone-50/70"
                  }`}
                >
                  <CornerDots />

                  {/* Active Progress Indicator Bar */}
                  {isSelected && (
                    <div className="absolute top-0 left-0 right-0 h-[2.5px] bg-stone-200/60 overflow-hidden">
                      <div
                        key={`prog-${animKey}-${item.id}`}
                        className="h-full bg-blue-500"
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
                    <span className="font-mono text-[13px] text-stone-500">
                      [{item.id}]
                    </span>
                  </div>

                  <h3
                    className={`font-mono text-[26px] md:text-[28px] font-normal tracking-tight transition-colors ${
                      isSelected ? "text-stone-900 font-medium" : "text-stone-500 group-hover:text-stone-800"
                    }`}
                  >
                    {item.endpoint}
                  </h3>

                  <p className="mt-2 font-sans text-[13px] leading-relaxed text-stone-500 font-light">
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
          <div className="relative flex flex-col bg-stone-100 p-6 md:p-8">
            <CornerDots />

            {/* Header: [CAPABILITIES] */}
            <div className="mb-6 flex items-center justify-between border-b border-stone-200 pb-3">
              <span className="font-mono text-[11px] uppercase tracking-[0.12em] text-stone-600 font-medium">
                [CAPABILITIES]
              </span>
              <span
                className={`font-mono text-[10px] text-stone-400 uppercase transition-opacity duration-200 ${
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
                    <div className="flex size-5.5 shrink-0 items-center justify-center rounded-xs border border-stone-300 bg-stone-50">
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
