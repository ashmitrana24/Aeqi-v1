import React from "react";
import { ShieldAlert, AlertTriangle, AlertCircle, Info } from "lucide-react";
import { cn } from "@/lib/utils";

interface SeverityPillProps {
  severity: string;
  className?: string;
  size?: "sm" | "md";
}

// Full class strings, so Tailwind's scanner can see them.
const SEVERITY = {
  critical: {
    label: "Critical",
    Icon: ShieldAlert,
    box: "border-[var(--sev-critical-border)] bg-[var(--sev-critical-bg)] text-[var(--sev-critical-text)]",
    icon: "text-[var(--sev-critical)]",
  },
  high: {
    label: "High",
    Icon: AlertTriangle,
    box: "border-[var(--sev-high-border)] bg-[var(--sev-high-bg)] text-[var(--sev-high-text)]",
    icon: "text-[var(--sev-high)]",
  },
  medium: {
    label: "Medium",
    Icon: AlertCircle,
    box: "border-[var(--sev-medium-border)] bg-[var(--sev-medium-bg)] text-[var(--sev-medium-text)]",
    icon: "text-[var(--sev-medium)]",
  },
  low: {
    label: "Low",
    Icon: Info,
    box: "border-[var(--sev-low-border)] bg-[var(--sev-low-bg)] text-[var(--sev-low-text)]",
    icon: "text-[var(--sev-low)]",
  },
} as const;

export function SeverityPill({ severity, className, size = "md" }: SeverityPillProps) {
  const sev = SEVERITY[(severity || "low").toLowerCase() as keyof typeof SEVERITY] ?? SEVERITY.low;
  const { Icon } = sev;

  return (
    <span
      className={cn(
        "inline-flex shrink-0 select-none items-center rounded-xs border font-mono uppercase tracking-wider",
        sev.box,
        size === "sm" ? "gap-1 px-1.5 py-0.5 text-[10px]" : "gap-1.5 px-2 py-0.5 text-[10.5px]",
        className,
      )}
    >
      <Icon className={cn(size === "sm" ? "size-3" : "size-3.5", sev.icon)} aria-hidden="true" />
      <span>{sev.label}</span>
    </span>
  );
}
