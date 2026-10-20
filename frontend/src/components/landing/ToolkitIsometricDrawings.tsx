"use client";

import React from "react";

import { ConfidenceIsometricScan } from "./ConfidenceIsometricScan";
import { FastGaugeScan } from "./FastGaugeScan";

export { ConfidenceIsometricScan, FastGaugeScan };

{/* ======================================================== */}
{/* CARD 1: CONFIDENCE SCORING ISOMETRIC DIAL GAUGE RIG       */}
{/* ======================================================== */}
export function ConfidenceScoringIsometric() {
  return (
    <div className="relative flex h-full min-h-[280px] w-full flex-col items-center justify-center overflow-hidden rounded-xs border border-stone-300 border-dashed p-4">
      <div className="absolute inset-0 bg-grid-stone opacity-60 pointer-events-none" />


      <div className="relative z-10 flex h-full w-full items-center justify-center">
        <ConfidenceIsometricScan />
      </div>

      {/* Blueprint Corner Crosshairs */}
      <div className="absolute top-2 left-2 size-2 border-t border-l border-stone-400/50" />
      <div className="absolute top-2 right-2 size-2 border-t border-r border-stone-400/50" />
      <div className="absolute bottom-2 left-2 size-2 border-b border-l border-stone-400/50" />
      <div className="absolute bottom-2 right-2 size-2 border-b border-r border-stone-400/50" />
    </div>
  );
}

{/* ======================================================== */}
{/* CARD 2: FAST MODE LOOPING METER GAUGE RIG                 */}
{/* ======================================================== */}
export function MultiSpeedModesIsometric() {
  return (
    <div className="relative flex h-full min-h-[280px] w-full flex-col items-center justify-center overflow-hidden rounded-xs border border-stone-300 border-dashed p-4">
      <div className="absolute inset-0 bg-grid-stone opacity-60 pointer-events-none" />


      <div className="relative z-10 flex h-full w-full items-center justify-center px-2 py-4">
        <FastGaugeScan />
      </div>

      {/* Blueprint Corner Crosshairs */}
      <div className="absolute top-2 left-2 size-2 border-t border-l border-stone-400/50" />
      <div className="absolute top-2 right-2 size-2 border-t border-r border-stone-400/50" />
      <div className="absolute bottom-2 left-2 size-2 border-b border-l border-stone-400/50" />
      <div className="absolute bottom-2 right-2 size-2 border-b border-r border-stone-400/50" />
    </div>
  );
}

