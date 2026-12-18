import type { ReactNode } from "react";
import { cn } from "@/lib/utils";
import { Kicker } from "./kicker";

export interface StatTileProps {
  label: ReactNode;
  value: ReactNode;
  /** Short supporting line under the value. */
  hint?: ReactNode;
  className?: string;
}

/** One measured number with a mono label: counts, scores, durations. */
export function StatTile({ label, value, hint, className }: StatTileProps) {
  return (
    <div className={cn("flex flex-col gap-1.5 bg-[var(--bg-card)] p-4", className)}>
      <Kicker>{label}</Kicker>
      <p className="font-mono text-2xl font-medium tabular-nums leading-none text-[var(--text-primary)]">{value}</p>
      {hint != null && <p className="text-xs text-[var(--text-secondary)]">{hint}</p>}
    </div>
  );
}

/** Row of stat tiles separated by 1px hairlines, as on the landing grid. */
export function StatGrid({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div
      className={cn(
        "grid grid-cols-2 gap-px overflow-hidden rounded-xs border border-[var(--border-subtle)] bg-[var(--border-subtle)] sm:grid-cols-4",
        className,
      )}
    >
      {children}
    </div>
  );
}
