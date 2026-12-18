import { forwardRef, type ButtonHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

export type TactileVariant = "primary" | "secondary" | "danger";
export type TactileSize = "sm" | "md";

const base =
  "inline-flex items-center justify-center gap-2 rounded-md border-x border-t border-b-2 font-mono uppercase " +
  "tracking-[0.84px] shadow-xs transition-colors cursor-pointer select-none " +
  "active:border-b active:translate-y-px disabled:cursor-not-allowed disabled:opacity-50 " +
  "disabled:active:translate-y-0 disabled:active:border-b-2 " +
  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]";

const variants: Record<TactileVariant, string> = {
  primary:
    "border-stone-950 bg-stone-900 text-stone-50 hover:bg-stone-800 " +
    "dark:border-stone-400 dark:border-b-stone-500 dark:bg-stone-100 dark:text-stone-900 dark:hover:bg-white",
  secondary:
    "border-stone-500 border-b-stone-600 bg-stone-50 text-stone-800 hover:bg-stone-100 hover:text-stone-900 " +
    "dark:border-stone-600 dark:border-b-stone-500 dark:bg-stone-900 dark:text-stone-100 dark:hover:bg-stone-800",
  danger:
    "border-red-800 bg-red-700 text-white hover:bg-red-800 " +
    "dark:border-red-900 dark:bg-red-700 dark:hover:bg-red-600",
};

const sizes: Record<TactileSize, string> = {
  sm: "h-8 px-3 text-[11.5px]",
  md: "h-10 px-4 text-[13px]",
};

/** Class string for the tactile button look, for links and other non-button elements. */
export function tactileButtonClasses(
  variant: TactileVariant = "primary",
  size: TactileSize = "md",
  className?: string,
): string {
  return cn(base, variants[variant], sizes[size], className);
}

export interface TactileButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: TactileVariant;
  size?: TactileSize;
}

/** The landing page's pressable button: mono caps label and a 2px bottom edge that compresses on press. */
export const TactileButton = forwardRef<HTMLButtonElement, TactileButtonProps>(function TactileButton(
  { variant = "primary", size = "md", className, type = "button", ...props },
  ref,
) {
  return <button ref={ref} type={type} className={tactileButtonClasses(variant, size, className)} {...props} />;
});
