import React from "react";
import { CheckCircle2, AlertTriangle, AlertOctagon } from "lucide-react";
import { cn } from "@/lib/utils";

interface RiskBadgeProps {
  band: "low" | "medium" | "high" | string;
  score?: number;
  hasWarning?: boolean;
  size?: "sm" | "md" | "lg";
  showLabelText?: boolean;
  className?: string;
}

export function getRiskBandLabel(band: string): string {
  const b = band?.toLowerCase();
  if (b === "high") return "Needs careful review";
  if (b === "medium") return "Review recommended";
  return "No significant issues found";
}

const BAND_STYLE: Record<string, string> = {
  high: "border-red-200 bg-red-50 text-red-800 dark:border-red-800/60 dark:bg-red-950/40 dark:text-red-300",
  medium: "border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-800/60 dark:bg-amber-950/40 dark:text-amber-300",
  low: "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/40 dark:text-emerald-300",
};

export function RiskBadge({
  band,
  score,
  hasWarning = false,
  size = "md",
  showLabelText = false,
  className,
}: RiskBadgeProps) {
  const b = (band || "low").toLowerCase();
  const label = getRiskBandLabel(b);
  const iconCls = size === "lg" ? "size-4" : "size-3.5";
  const Icon = b === "high" ? AlertOctagon : b === "medium" ? AlertTriangle : CheckCircle2;

  return (
    <span
      className={cn(
        "inline-flex select-none items-center gap-1.5 rounded-xs border font-mono uppercase tracking-wider",
        BAND_STYLE[b] ?? BAND_STYLE.low,
        size === "sm" && "px-1.5 py-0.5 text-[10.5px]",
        size === "md" && "px-2 py-1 text-[11px]",
        size === "lg" && "px-3 py-1.5 text-xs",
        className,
      )}
      data-testid="risk-badge"
    >
      <Icon className={cn(iconCls, "shrink-0")} aria-hidden="true" />
      <span className="font-semibold">{b.toUpperCase()}</span>
      {score !== undefined && <span className="tabular-nums opacity-80">({score})</span>}
      {hasWarning && (
        <span className="cursor-help font-bold" title="Analysis ran with coverage caveats. See the warnings.">
          *
        </span>
      )}
      {showLabelText && (
        <span className="border-l border-current/25 pl-2 font-sans text-xs normal-case tracking-normal">{label}</span>
      )}
    </span>
  );
}
