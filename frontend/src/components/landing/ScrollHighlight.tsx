"use client";

import React, { useEffect, useState, useRef } from "react";

interface ScrollHighlightProps {
  children: React.ReactNode;
  className?: string;
  bgClassName?: string;
  borderClassName?: string;
  delay?: number;
}

export function ScrollHighlight({
  children,
  className = "",
  bgClassName = "bg-[#dbeafe]",
  borderClassName = "border border-blue-200/60",
  delay = 0,
}: ScrollHighlightProps) {
  const containerRef = useRef<HTMLSpanElement>(null);
  const [reducedMotion] = useState(() => {
    if (typeof window !== "undefined") {
      return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    }
    return false;
  });
  const [isHighlighted, setIsHighlighted] = useState(reducedMotion);

  useEffect(() => {
    if (reducedMotion) return;

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) {
          setIsHighlighted(true);
          observer.disconnect();
        }
      },
      { threshold: 0.1 }
    );

    if (containerRef.current) {
      observer.observe(containerRef.current);
    }

    return () => observer.disconnect();
  }, [reducedMotion]);

  const delayInSec = delay > 5 ? delay / 1000 : delay;

  return (
    <span
      ref={containerRef}
      className={`relative inline-block px-2.5 py-0.5 font-normal text-stone-900 ${className}`}
    >
      {/* Animated Highlight Sweep Layer */}
      <span
        aria-hidden="true"
        className={`absolute inset-0 rounded-xs ${bgClassName} ${borderClassName} will-change-transform pointer-events-none`}
        style={{
          transformOrigin: "left center",
          transform: isHighlighted ? "scaleX(1)" : "scaleX(0)",
          transition: reducedMotion
            ? "none"
            : `transform 0.85s cubic-bezier(0.16, 1, 0.3, 1) ${delayInSec}s`,
        }}
      />
      {/* Content sits above the highlight */}
      <span className="relative z-10">{children}</span>
    </span>
  );
}
