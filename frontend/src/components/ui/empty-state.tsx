import type { ReactNode } from "react";
import { cn } from "@/lib/utils";
import { Kicker } from "./kicker";

export interface EmptyStateProps {
  icon?: ReactNode;
  kicker?: ReactNode;
  title: ReactNode;
  description?: ReactNode;
  /** Usually one TactileButton. */
  action?: ReactNode;
  className?: string;
}

/** Placeholder for a list or panel with nothing in it yet, on a faint stone grid. */
export function EmptyState({ icon, kicker, title, description, action, className }: EmptyStateProps) {
  return (
    <div
      className={cn(
        "bg-grid-stone flex flex-col items-center justify-center gap-3 rounded-xs border border-dashed border-[var(--border-hover)] px-6 py-12 text-center",
        className,
      )}
    >
      {icon != null && (
        <div
          aria-hidden="true"
          className="flex size-10 items-center justify-center rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] text-[var(--text-secondary)]"
        >
          {icon}
        </div>
      )}
      {kicker != null && <Kicker>{kicker}</Kicker>}
      <h3 className="text-base font-semibold text-[var(--text-primary)]">{title}</h3>
      {description != null && (
        <p className="max-w-sm text-sm leading-relaxed text-[var(--text-secondary)]">{description}</p>
      )}
      {action != null && <div className="mt-2">{action}</div>}
    </div>
  );
}
