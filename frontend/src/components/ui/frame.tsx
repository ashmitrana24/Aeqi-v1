import type { HTMLAttributes, ReactNode } from "react";
import { CornerDots } from "@/components/landing/Icons";
import { cn } from "@/lib/utils";
import { Kicker } from "./kicker";

export interface FrameProps extends Omit<HTMLAttributes<HTMLElement>, "title"> {
  /** Mono caps label shown in the frame's header strip. */
  kicker?: ReactNode;
  /** Controls shown at the right of the header strip. */
  actions?: ReactNode;
  /** Show the four registration dots in the corners. Default true. */
  dots?: boolean;
  /** Remove the body padding, e.g. for tables that run edge to edge. */
  flush?: boolean;
  as?: "section" | "div" | "article";
}

/** Bordered card with architectural corner dots, the workbench's basic container. */
export function Frame({
  kicker,
  actions,
  dots = true,
  flush = false,
  as: Tag = "section",
  className,
  children,
  ...props
}: FrameProps) {
  const hasHeader = kicker != null || actions != null;
  return (
    <Tag
      className={cn(
        "relative rounded-xs border border-[var(--border-subtle)] bg-[var(--bg-card)] shadow-[0_1px_3px_rgba(0,0,0,0.03)]",
        className,
      )}
      {...props}
    >
      {dots && <CornerDots dotClassName="bg-stone-300 dark:bg-stone-600" />}
      {hasHeader && (
        <div className="flex min-h-11 items-center justify-between gap-3 border-b border-[var(--border-subtle)] px-6 py-2.5">
          {kicker != null ? <Kicker>{kicker}</Kicker> : <span />}
          {actions != null && <div className="flex items-center gap-2">{actions}</div>}
        </div>
      )}
      <div className={flush ? undefined : "p-6"}>{children}</div>
    </Tag>
  );
}
