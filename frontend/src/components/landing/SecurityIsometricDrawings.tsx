"use client";

import React from "react";

import { AeqiHybridDrawing } from "./AeqiHybridDrawing";

{/* ======================================================== */}
{/* DIAGRAM 1: CLOUD, BYOC, OR HYBRID DEPLOYMENT ISOMETRIC   */}
{/* ======================================================== */}
export function DeploymentIsometricDrawing() {
  return (
    <div className="relative flex h-full w-full items-center justify-center overflow-hidden rounded-xs border border-amber-200/90 border-dashed p-3 sm:p-5 bg-stone-50">
      <div className="w-full max-w-[420px] lg:max-w-[460px] overflow-hidden rounded-lg border border-[#ecd9c6] shadow-sm">
        <AeqiHybridDrawing />
      </div>

      {/* Blueprint Corner Crosshairs */}
      <div className="absolute top-2.5 left-2.5 size-2.5 border-t border-l border-amber-400 pointer-events-none" />
      <div className="absolute top-2.5 right-2.5 size-2.5 border-t border-r border-amber-400 pointer-events-none" />
      <div className="absolute bottom-2.5 left-2.5 size-2.5 border-b border-l border-amber-400 pointer-events-none" />
      <div className="absolute bottom-2.5 right-2.5 size-2.5 border-b border-r border-amber-400 pointer-events-none" />
    </div>
  );
}

import { AeqiComplianceDrawing } from "./AeqiComplianceDrawing";

export { AeqiHybridDrawing, AeqiComplianceDrawing };

{/* ======================================================== */}
{/* DIAGRAM 2: SOC 2, HIPAA, & GDPR REGULATORY SEALS         */}
{/* ======================================================== */}
export function ComplianceSealsIsometricDrawing() {
  return (
    <div className="relative flex h-full w-full items-center justify-center overflow-hidden rounded-xs border border-amber-200/90 border-dashed p-3 sm:p-5 bg-stone-50">
      <div className="w-full max-w-[420px] lg:max-w-[460px] overflow-hidden rounded-lg border border-[#ecd9c6] shadow-sm">
        <AeqiComplianceDrawing />
      </div>

      {/* Blueprint Corner Crosshairs */}
      <div className="absolute top-2.5 left-2.5 size-2.5 border-t border-l border-amber-400 pointer-events-none" />
      <div className="absolute top-2.5 right-2.5 size-2.5 border-t border-r border-amber-400 pointer-events-none" />
      <div className="absolute bottom-2.5 left-2.5 size-2.5 border-b border-l border-amber-400 pointer-events-none" />
      <div className="absolute bottom-2.5 right-2.5 size-2.5 border-b border-r border-amber-400 pointer-events-none" />
    </div>
  );
}

