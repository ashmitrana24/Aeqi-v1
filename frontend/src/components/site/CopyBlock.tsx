"use client";

import React, { useEffect, useState } from "react";
import { CheckIcon, CopyIcon } from "@/components/landing/Icons";

/** Commands with a copy button. */
export function CopyBlock({ title, lines }: { title: string; lines: string[] }) {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");

  useEffect(() => {
    if (state === "idle") return;
    const timer = setTimeout(() => setState("idle"), 2000);
    return () => clearTimeout(timer);
  }, [state]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(lines.join("\n"));
      setState("copied");
    } catch {
      setState("failed");
    }
  }

  return (
    <div className="min-w-0 overflow-hidden rounded-xs border border-stone-800 bg-stone-900 shadow-sm">
      <div className="flex items-center justify-between gap-3 border-b border-stone-700 py-1.5 pr-1.5 pl-4">
        <p className="text-[13px] text-stone-300">{title}</p>
        <button
          type="button"
          onClick={copy}
          className="inline-flex min-h-9 cursor-pointer items-center gap-1.5 rounded-md px-3 text-[12.5px] text-stone-300 transition-colors hover:bg-stone-800 hover:text-white focus-visible:outline-2 focus-visible:outline-white"
        >
          {state === "copied" ? <CheckIcon /> : <CopyIcon />}
          <span aria-live="polite">{state === "copied" ? "Copied" : state === "failed" ? "Select and copy" : "Copy"}</span>
        </button>
      </div>
      <pre className="overflow-x-auto p-4 font-mono text-[13px] leading-[1.9] text-stone-100" tabIndex={0}>
        {lines.join("\n")}
      </pre>
    </div>
  );
}
