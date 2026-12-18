import type { HTMLAttributes } from "react";
import { cn } from "@/lib/utils";

/** Small mono uppercase label that sits above a heading or names a panel. */
export function Kicker({ className, ...props }: HTMLAttributes<HTMLParagraphElement>) {
  return (
    <p
      className={cn(
        "font-mono text-[10.5px] font-semibold uppercase leading-tight tracking-[1.4px] text-[var(--text-muted)]",
        className,
      )}
      {...props}
    />
  );
}
