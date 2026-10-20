"use client";

import React from "react";

export function AnimatedGradientBackground() {
  return (
    <div className="absolute inset-0 size-full overflow-hidden select-none pointer-events-none z-0 bg-[#e8f1fc]">
      {/* Inline styles for hardware-accelerated smooth organic motion */}
      <style>{`
        @keyframes orb1 {
          0%, 100% {
            transform: translate(0%, 0%) scale(1) rotate(0deg);
          }
          33% {
            transform: translate(-12%, -8%) scale(1.12) rotate(15deg);
          }
          66% {
            transform: translate(8%, -14%) scale(0.92) rotate(-10deg);
          }
        }
        @keyframes orb2 {
          0%, 100% {
            transform: translate(0%, 0%) scale(1) rotate(0deg);
          }
          50% {
            transform: translate(-15%, 8%) scale(1.18) rotate(25deg);
          }
        }
        @keyframes orb3 {
          0%, 100% {
            transform: translate(0%, 0%) scale(1);
          }
          40% {
            transform: translate(14%, -10%) scale(1.15);
          }
          75% {
            transform: translate(-8%, 6%) scale(0.88);
          }
        }
        @keyframes orb4 {
          0%, 100% {
            transform: translate(0%, 0%) scale(1);
          }
          50% {
            transform: translate(8%, 10%) scale(1.1);
          }
        }
        @keyframes orb5 {
          0%, 100% {
            transform: scale(0.95);
            opacity: 0.45;
          }
          50% {
            transform: scale(1.15);
            opacity: 0.75;
          }
        }
        .anim-orb-1 {
          animation: orb1 16s ease-in-out infinite;
          will-change: transform;
        }
        .anim-orb-2 {
          animation: orb2 20s ease-in-out infinite;
          will-change: transform;
        }
        .anim-orb-3 {
          animation: orb3 18s ease-in-out infinite;
          will-change: transform;
        }
        .anim-orb-4 {
          animation: orb4 22s ease-in-out infinite;
          will-change: transform;
        }
        .anim-orb-5 {
          animation: orb5 12s ease-in-out infinite;
          will-change: transform, opacity;
        }
        @media (prefers-reduced-motion: reduce) {
          .anim-orb-1, .anim-orb-2, .anim-orb-3, .anim-orb-4, .anim-orb-5 {
            animation: none !important;
          }
        }
      `}</style>

      {/* Multi-layer Canvas / Mesh Gradient Layer */}
      <div className="relative size-full overflow-hidden">
        {/* Base Light Wash */}
        <div className="absolute inset-0 bg-gradient-to-br from-[#ffffff] via-[#e2edfc] to-[#bfdbfe]" />

        {/* Orb 1: Rich Royal Indigo / Violet on Bottom-Right */}
        <div className="anim-orb-1 absolute -bottom-24 -right-24 h-[560px] w-[620px] rounded-full bg-gradient-to-tr from-[#312e81] via-[#4338ca] to-[#6366f1] opacity-90 blur-[85px]" />

        {/* Orb 2: Deep Vivid Cobalt / Electric Blue on Right & Mid */}
        <div className="anim-orb-2 absolute top-1/4 -right-16 h-[520px] w-[580px] rounded-full bg-gradient-to-l from-[#1d4ed8] via-[#2563eb] to-[#3b82f6] opacity-85 blur-[75px]" />

        {/* Orb 3: Cyan / Sky Blue in Center-Left */}
        <div className="anim-orb-3 absolute -bottom-16 left-1/4 h-[460px] w-[520px] rounded-full bg-gradient-to-tr from-[#2563eb] via-[#38bdf8] to-[#60a5fa] opacity-80 blur-[70px]" />

        {/* Orb 4: Ice White / Pure White Luminance in Top-Left */}
        <div className="anim-orb-4 absolute -top-24 -left-24 h-[580px] w-[640px] rounded-full bg-gradient-to-br from-[#ffffff] via-[#f0f7ff] to-[#dbeafe] opacity-95 blur-[65px]" />

        {/* Orb 5: Mid-tone Floating Radiant Accent */}
        <div className="anim-orb-5 absolute top-1/3 left-1/2 -translate-x-1/2 h-[380px] w-[440px] rounded-full bg-gradient-to-r from-[#60a5fa] via-[#3b82f6] to-[#4f46e5] opacity-55 blur-[55px]" />
      </div>

      {/* High-frequency Organic Grain Texture */}
      <svg
        className="absolute inset-0 size-full opacity-[0.12] mix-blend-overlay pointer-events-none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <filter id="mesh-grain">
          <feTurbulence
            type="fractalNoise"
            baseFrequency="0.75"
            numOctaves="3"
            stitchTiles="stitch"
          />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width="100%" height="100%" filter="url(#mesh-grain)" />
      </svg>
    </div>
  );
}
