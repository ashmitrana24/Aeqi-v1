"use client";

import React, { useEffect, useState } from "react";
import { cn } from "@/lib/utils";

interface RiskGaugeProps {
  score: number;
  /** Server-assigned band. Colours the arc so it always agrees with the risk badge. */
  band?: string;
  size?: number;
  className?: string;
}

export function RiskGauge({ score, band, size = 120, className }: RiskGaugeProps) {
  const [animatedScore, setAnimatedScore] = useState(score);

  useEffect(() => {
    // Check if user prefers reduced motion
    const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReducedMotion) {
      const id = requestAnimationFrame(() => setAnimatedScore(score));
      return () => cancelAnimationFrame(id);
    }

    const timer = setTimeout(() => {
      setAnimatedScore(score);
    }, 100);
    return () => clearTimeout(timer);
  }, [score]);

  // Semicircle gauge geometry
  const strokeWidth = 10;
  const radius = (size - strokeWidth) / 2;
  const center = size / 2;
  // Circumference of semicircle = Math.PI * radius
  const arcLength = Math.PI * radius;
  // Clamped ratio
  const ratio = Math.max(0, Math.min(100, animatedScore)) / 100;
  const strokeDashoffset = arcLength * (1 - ratio);

  // The band comes from the server, which also escalates on tampering, so prefer it.
  // The fallback mirrors the server defaults (medium >= 8, high >= 60).
  const b = band?.toLowerCase() ?? (score >= 60 ? "high" : score >= 8 ? "medium" : "low");
  const strokeColor = b === "high" ? "var(--sev-critical)" : b === "medium" ? "var(--sev-medium)" : "#059669";

  return (
    <div
      className={cn("relative flex flex-col items-center justify-center select-none", className)}
      style={{ width: size, height: size * 0.65 }}
      data-testid="risk-gauge"
      role="img"
      aria-label={`Integrity score ${Math.round(score)} out of 100`}
    >
      <svg
        width={size}
        height={size / 2 + strokeWidth}
        viewBox={`0 0 ${size} ${size / 2 + strokeWidth}`}
        className="overflow-visible"
        aria-hidden="true"
      >
        {/* Background track arc */}
        <path
          d={`M ${strokeWidth / 2} ${center} A ${radius} ${radius} 0 0 1 ${size - strokeWidth / 2} ${center}`}
          fill="none"
          stroke="currentColor"
          className="text-[var(--bg-card-muted)]"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
        />
        {/* Animated fill arc */}
        <path
          d={`M ${strokeWidth / 2} ${center} A ${radius} ${radius} 0 0 1 ${size - strokeWidth / 2} ${center}`}
          fill="none"
          stroke={strokeColor}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={arcLength}
          strokeDashoffset={strokeDashoffset}
          style={{
            transition: "stroke-dashoffset 800ms cubic-bezier(0.16, 1, 0.3, 1)",
          }}
        />
      </svg>
      {/* Central score readout */}
      <div className="absolute bottom-0 flex flex-col items-center text-center">
        <span className="font-mono text-3xl font-medium leading-none tracking-tight text-[var(--text-primary)] tabular-nums" aria-hidden="true">
          {Math.round(animatedScore)}
        </span>
        <span className="mt-1.5 font-mono text-[10px] font-semibold uppercase tracking-[1.4px] text-[var(--text-muted)]" aria-hidden="true">
          Score
        </span>
      </div>
    </div>
  );
}
