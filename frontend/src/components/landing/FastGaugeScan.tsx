"use client";

import React, { useEffect, useRef, useId } from "react";

export interface FastGaugeProps {
  label?: string;
  from?: number;
  to?: number;
  loop?: number;
  speed?: number;
  className?: string;
  onComplete?: () => void;
}

export function FastGaugeScan({
  label = "Rule checks",
  from = 0,
  to = 1,
  loop = 7,
  speed = 1,
  className = "",
  onComplete,
}: FastGaugeProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const onCompleteRef = useRef(onComplete);

  useEffect(() => {
    onCompleteRef.current = onComplete;
  }, [onComplete]);

  const uniqueReactId = useId().replace(/:/g, "");

  useEffect(() => {
    const root = containerRef.current;
    if (!root) return;

    const F = 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';
    const LABEL = label || "Rule checks";
    const FROM = from ?? 0;
    const TO = to ?? 1;
    const T = loop || 7;
    const uid = uniqueReactId;

    const CX = 369,
      CY = 328,
      RO = 236,
      RI = 148,
      RT = 185,
      A0 = 172,
      A1 = 4;

    const clamp = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
    const ease = (v: number) => {
      v = clamp(v);
      return v < 0.5 ? 4 * v * v * v : 1 - Math.pow(-2 * v + 2, 3) / 2;
    };

    const pt = (r: number, a: number): [number, number] => {
      const t = (a * Math.PI) / 180;
      return [CX + r * Math.cos(t), CY - r * Math.sin(t)];
    };

    const xy = (p: [number, number]) => p[0].toFixed(1) + " " + p[1].toFixed(1);

    const sector = (r1: number, r2: number, hi: number, lo: number) =>
      "M" +
      xy(pt(r2, hi)) +
      "A" +
      r2 +
      " " +
      r2 +
      " 0 0 1 " +
      xy(pt(r2, lo)) +
      "L" +
      xy(pt(r1, lo)) +
      "A" +
      r1 +
      " " +
      r1 +
      " 0 0 0 " +
      xy(pt(r1, hi)) +
      "Z";

    const ang = (v: number) => A0 - (A0 - A1) * v;

    const styles = `
      .fg-${uid} {
        position: relative;
        width: 100%;
        max-width: 440px;
        aspect-ratio: 488/256;
        margin: 0 auto;
        color-scheme: light;
        font-family: ${F};
      }
      .fg-${uid} svg {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        overflow: visible;
      }
      .fg-${uid} .sg { stroke: #a6a09b; stroke-width: 1.3; stroke-linejoin: round; }
      .fg-${uid} .dv { stroke: #a6a09b; stroke-width: 1.3; }
      .fg-${uid} .base { stroke: #b3afab; stroke-width: 3; stroke-linecap: butt; }
      .fg-${uid} .tk { fill: #fff; stroke: #b9b6b3; stroke-width: 1; }
      .fg-${uid} .tl { fill: none; stroke: #d6d3d1; stroke-width: .9; }
      .fg-${uid} .pr { fill: none; stroke: url(#GG${uid}); stroke-width: 7; stroke-linecap: round; }
      .fg-${uid} .ks { fill: #44403c; opacity: .14; }
      .fg-${uid} .ko { fill: #fff; stroke: #0e7541; stroke-width: 1.7; }
      .fg-${uid} .ki { fill: #aff6d2; stroke: #0e7541; stroke-width: 1.5; }
      .fg-${uid} .lb { fill: #8d8a87; }
      .fg-${uid} .lr { fill: #fff; stroke: #8d8a87; stroke-width: 1.3; }
      .fg-${uid} .lt { fill: #6b6560; font: 700 14px ${F}; text-anchor: middle; }
    `;

    let s = `
      <style>${styles}</style>
      <svg viewBox="125 84 488 256" role="presentation">
        <defs>
          <linearGradient id="GG${uid}" gradientUnits="userSpaceOnUse" x1="${
      CX - RT
    }" y1="0" x2="${CX + RT}" y2="0">
            <stop offset="0" stop-color="#fdeea5"/>
            <stop offset=".45" stop-color="#d3e79e"/>
            <stop offset="1" stop-color="#4de098"/>
          </linearGradient>
        </defs>
    `;

    const zones: [number, number, string][] = [
      [180, 135, "#ffffff"],
      [135, 90, "#f8fffb"],
      [90, 45, "#dff6eb"],
      [45, 0, "#d3fbe8"],
    ];

    zones.forEach((z) => {
      s += `<path class="sg" fill="${z[2]}" d="${sector(RI, RO, z[0], z[1])}"/>`;
    });

    const dividerRadii: [number, number][] = [
      [RI, RT - 9],
      [RT + 9, RO],
    ];

    dividerRadii.forEach((r) => {
      [135, 90, 45].forEach((a) => {
        s += `<path class="dv" d="M${xy(pt(r[0], a))}L${xy(pt(r[1], a))}"/>`;
      });
    });

    s += `<path class="tk" d="${sector(RT - 8, RT + 8, 176, 2)}"/>`;

    [RT - 14, RT + 14].forEach((r) => {
      s += `<path class="tl" d="M${xy(pt(r, 178))}A${r} ${r} 0 0 1 ${xy(
        pt(r, 1)
      )}"/>`;
    });

    s += `<path class="base" d="M133 329.5H221M517 329.5H605"/>`;
    s += `<path class="pr" id="pr${uid}" d="" style="stroke:url(#GG${uid})"/>`;
    s += `<g id="kn${uid}"><circle class="ks" cx="1.5" cy="3.5" r="11"/><circle class="ko" r="11"/><circle class="ki" r="7"/></g>`;

    const lw = Math.max(92, Math.round(LABEL.length * 8 + 30));
    s += `
      <g transform="translate(${CX - lw / 2} 262)">
        <rect class="lb" x="1.5" y="2.5" width="${lw}" height="39" rx="2"/>
        <rect class="lr" width="${lw}" height="39" rx="2"/>
        <text class="lt" x="${lw / 2}" y="24.5">${LABEL}</text>
      </g>
    </svg>`;

    root.className = `fg-${uid} ${className}`;
    root.innerHTML = s;

    const pr = root.querySelector(`#pr${uid}`) as SVGPathElement | null;
    const kn = root.querySelector(`#kn${uid}`) as SVGGElement | null;

    function render(time: number) {
      if (!pr || !kn) return;
      const u =
        time < 0.5
          ? 0
          : time < 3.7
          ? ease((time - 0.5) / 3.2)
          : time < 5.2
          ? 1
          : 1 - ease((time - 5.2) / 1.5);
      const v = FROM + (TO - FROM) * u;
      const a = ang(v);
      const p = pt(RT, a);
      const a0 = ang(FROM);

      pr.setAttribute(
        "d",
        Math.abs(a0 - a) < 0.4
          ? ""
          : `M${xy(pt(RT, a0))}A${RT} ${RT} 0 0 1 ${xy(p)}`
      );
      kn.setAttribute(
        "transform",
        `translate(${p[0].toFixed(1)} ${p[1].toFixed(1)})`
      );
    }

    let raf = 0;
    let t0 = 0;
    let running = false;
    let io: IntersectionObserver | null = null;
    let completedOnce = false;

    function frame(ms: number) {
      if (!t0) t0 = ms;
      const elapsed = ((ms - t0) / 1000) * speed;
      if (elapsed >= T && !completedOnce) {
        completedOnce = true;
        onCompleteRef.current?.();
      }
      render(elapsed % T);
      raf = requestAnimationFrame(frame);
    }

    function start() {
      if (!running) {
        running = true;
        t0 = 0;
        raf = requestAnimationFrame(frame);
      }
    }

    function stop() {
      running = false;
      cancelAnimationFrame(raf);
    }

    const still =
      typeof window !== "undefined" &&
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (still) {
      render(4);
    } else if (typeof window !== "undefined" && "IntersectionObserver" in window) {
      io = new IntersectionObserver((entries) => {
        if (entries[0].isIntersecting) {
          start();
        } else {
          stop();
        }
      });
      io.observe(root);
    } else {
      start();
    }

    return () => {
      stop();
      io?.disconnect();
      root.innerHTML = "";
    };
  }, [label, from, to, loop, speed, className, uniqueReactId]);

  return <div ref={containerRef} />;
}
