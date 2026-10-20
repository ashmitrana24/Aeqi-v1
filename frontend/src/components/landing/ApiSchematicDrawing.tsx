"use client";

import React from "react";
import { AuditIsometricScan } from "./AuditIsometricScan";
import { VerifyIsometricScan } from "./VerifyIsometricScan";
import { RedlineIsometricScan } from "./RedlineIsometricScan";
import { RiskIsometricScan } from "./RiskIsometricScan";
import { IntegrityIsometricScan } from "./IntegrityIsometricScan";

interface ApiSchematicProps {
  endpoint: string; // "/audit", "/verify", "/redline", "/risk", "/integrity"
  id: string;
  isTransitioning?: boolean;
  onComplete?: () => void;
}

export function ApiSchematicDrawing({
  endpoint,
  id,
  isTransitioning,
  onComplete,
}: ApiSchematicProps) {
  return (
    <div className="relative flex h-full w-full flex-col items-center justify-center overflow-hidden rounded-xs border border-[#C6D2E2] border-dashed p-4">
      {/* Blueprint Grid Background */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          backgroundColor: "#eaf2fd",
          backgroundImage: `
            linear-gradient(to right, rgba(147, 197, 253, 0.35) 1px, transparent 1px),
            linear-gradient(to bottom, rgba(147, 197, 253, 0.35) 1px, transparent 1px)
          `,
          backgroundSize: "24px 24px",
        }}
      />

      {/* Atmospheric lighting gradient overlay */}
      <div className="absolute inset-0 bg-gradient-to-tr from-blue-100/40 via-transparent to-white/60 pointer-events-none" />

      {/* Dynamic Schematic Visual based on Tab */}
      <div
        className={`relative z-10 flex h-full w-full items-center justify-center py-4 transition-all ${
          isTransitioning
            ? "opacity-0 scale-[0.985] blur-[0.5px] duration-180 ease-in"
            : "opacity-100 scale-100 blur-0 duration-300 ease-out"
        }`}
      >
        {endpoint === "/verify" && <VerifyIsometricScan onComplete={onComplete} />}
        {endpoint === "/audit" && <AuditIsometricScan onComplete={onComplete} />}
        {endpoint === "/redline" && <RedlineIsometricScan onComplete={onComplete} />}
        {endpoint === "/risk" && <RiskIsometricScan onComplete={onComplete} />}
        {endpoint === "/integrity" && <IntegrityIsometricScan onComplete={onComplete} />}
      </div>

      {/* Blueprint Corner Crosshairs */}
      <div className="absolute top-2.5 left-2.5 size-2.5 border-t border-l border-blue-400" />
      <div className="absolute top-2.5 right-2.5 size-2.5 border-t border-r border-blue-400" />
      <div className="absolute bottom-2.5 left-2.5 size-2.5 border-b border-l border-blue-400" />
      <div className="absolute bottom-2.5 right-2.5 size-2.5 border-b border-r border-blue-400" />
    </div>
  );
}
