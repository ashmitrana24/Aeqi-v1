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
  bgClassName = "bg-[var(--hue-tint,#dbeafe)]",
  borderClassName = "border border-[var(--hue-line,#b0cff6)]",
  delay = 0,
}: ScrollHighlightProps) {
  const containerRef = useRef<HTMLSpanElement>(null);
  const [isHighlighted, setIsHighlighted] = useState(false);

  useEffect(() => {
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
  }, []);

  const delayInSec = delay > 5 ? delay / 1000 : delay;

  return (
    <span
      ref={containerRef}
      className={`relative inline-block px-2.5 py-0.5 font-normal text-stone-900 ${className}`}
    >
      {/* Animated Highlight Sweep Layer */}
      <span
        aria-hidden="true"
        className={`absolute inset-0 rounded-xs ${bgClassName} ${borderClassName} will-change-transform pointer-events-none motion-reduce:transition-none!`}
        style={{
          transformOrigin: "left center",
          transform: isHighlighted ? "scaleX(1)" : "scaleX(0)",
          transition: `transform 0.85s cubic-bezier(0.16, 1, 0.3, 1) ${delayInSec}s`,
        }}
      />
      {/* Content sits above the highlight */}
      <span className="relative z-10">{children}</span>
    </span>
  );
}
