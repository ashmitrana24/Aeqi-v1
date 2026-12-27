"use client";

import React, { useEffect, useRef, useId } from "react";

export interface AccuracyChartScanProps {
  title?: string;
  value?: number;
  badge?: string;
  loop?: number;
  className?: string;
}

export function AccuracyChartScan({
  title = "Planted changes found, per contract",
  value = 94.9,
  badge = "94 / 99",
  loop = 9,
  className = "",
}: AccuracyChartScanProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const uniqueReactId = useId().replace(/:/g, "");

  useEffect(() => {
    const root = containerRef.current;
    if (!root) return;

    const id = uniqueReactId;
    const TITLE = title;
    const VAL = value == null ? 94.9 : value;
    const T = loop || 9;

    const clamp = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
    const ease = (v: number) => {
      const cv = clamp(v);
      return 0.5 - 0.5 * Math.cos(Math.PI * cv);
    };

    /* Changes found out of 9 in each of the 11 contracts (G01 to T03), as recorded in
       eval/results/independent_tamper.json. The y scale matches the labels below. */
    const FOUND = [8, 9, 9, 8, 9, 7, 8, 9, 9, 9, 9];
    const pts = FOUND.map((n, i) => [
      Math.round(105 + (413 * i) / (FOUND.length - 1)),
      Math.round(142.5 + (100 - (100 * n) / 9) * 4.93),
    ]);
    const d = "M" + pts.map((p) => p[0] + " " + p[1]).join("L");
    const rc = (c: string, x: number, y: number, w: number, h: number, r?: number) =>
      `<rect class="${c}" x="${x}" y="${y}" width="${w}" height="${h}"${
        r ? ` rx="${r}"` : ""
      }/>`;

    const F = 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';
    const styles = `
      .ac-${id} {
        position: relative;
        width: 100%;
        max-width: 415px;
        aspect-ratio: 554/290;
        margin: 0 auto;
        color-scheme: light;
        font-family: ${F};
      }
      .ac-${id} svg {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        overflow: visible;
      }
      .ac-${id} .sh { fill: #a6a09a; }
      .ac-${id} .cd { fill: #fff; stroke: #c4c0bc; stroke-width: 1.1; }
      .ac-${id} .tt { fill: #76706c; font-family: ${F}; font-weight: 500; font-size: 16px; }
      .ac-${id} .bg { fill: #262422; font-family: ${F}; font-weight: 700; font-size: 24px; font-variant-numeric: tabular-nums; }
      .ac-${id} .pc { fill: #a49f9a; font-family: ${F}; font-weight: 400; font-size: 17px; }
      .ac-${id} .bd { fill: #e1f6eb; }
      .ac-${id} .bt { fill: #129d59; font-family: ${F}; font-weight: 500; font-size: 14px; font-variant-numeric: tabular-nums; text-anchor: middle; }
      .ac-${id} .sk { fill: #f3f3f2; }
      .ac-${id} .yl { fill: #76706c; font-family: ${F}; font-weight: 400; font-size: 14px; }
      .ac-${id} .gl { stroke: #e8e6e4; stroke-width: 1; }
      .ac-${id} .ln { fill: none; stroke-width: 2.6; stroke-linecap: round; stroke-linejoin: round; stroke-dasharray: 1 2; stroke-dashoffset: 1; }
    `;

    let s = `<style>${styles}</style>`;
    s += `<svg viewBox="4 2 554 290" role="presentation">
      <defs>
        <linearGradient id="lg${id}" gradientUnits="userSpaceOnUse" x1="0" y1="165" x2="0" y2="200">
          <stop offset="0" stop-color="#78e45c"/>
          <stop offset="1" stop-color="#fccd52"/>
        </linearGradient>
      </defs>`;
    s += rc("sh", 14, 15, 534, 268, 1) + rc("cd", 14, 12, 534, 268, 1);
    s += `<text class="tt" x="42" y="47">${TITLE}</text>`;
    s +=
      rc("sk", 369, 33, 54, 14, 2) +
      rc("sk", 433, 33, 86, 14, 2) +
      rc("sk", 433, 54, 86, 8, 2) +
      rc("sk", 462, 68, 56, 8, 2);
    s += `<g id="nm${id}">
      <text x="42" y="90">
        <tspan class="bg" id="bv${id}">0.0</tspan>
        <tspan class="pc" id="pc${id}" x="100" y="90">% found</tspan>
      </text>
      <rect class="bd" id="bb${id}" x="187" y="63" width="67" height="29" rx="3"/>
      <text class="bt" id="bc${id}" x="220.5" y="83">${badge}</text>
    </g>`;
    const yLevels: [string, number, number][] = [
      ["100%", 148, 142.5],
      ["91%", 192, 187],
      ["85%", 221, 217],
      ["79%", 250, 246],
    ];
    yLevels.forEach((r) => {
      s += `<text class="yl" x="37" y="${r[1]}">${r[0]}</text><path class="gl" d="M105 ${r[2]}H518"/>`;
    });
    s += `<path class="ln" id="ln${id}" d="${d}" pathLength="1" stroke="url(#lg${id})" opacity="0"/></svg>`;

    root.className = `ac-${id} ${className}`;
    root.innerHTML = s;

    const q = (k: string) => root.querySelector<SVGElement>(`#${k}${id}`);
    const ln = q("ln");
    const bv = q("bv");
    const pc = q("pc");
    const bb = q("bb");
    const bc = q("bc");
    const nm = q("nm");
    let lastV = "";

    function render(time: number) {
      if (!ln || !bv || !pc || !bb || !bc || !nm) return;

      const out = 1 - ease((time - 8.2) / 0.7);
      const fi = ease(time / 0.4) * out;
      const u = ease((time - 0.5) / 4.4);
      const b = ease((time - 5.2) / 1.3);

      ln.style.strokeDashoffset = (1 - u).toFixed(4);
      ln.setAttribute("opacity", (u < 0.004 ? 0 : out).toFixed(3));
      nm.setAttribute("opacity", fi.toFixed(3));

      const v = (VAL * u).toFixed(1);

      if (v !== lastV) {
        lastV = v;
        bv.textContent = v;
        /* keep "% found" and the badge flowing right after the number */
        let w = 0;
        try {
          w = (bv as unknown as SVGTextContentElement).getComputedTextLength();
        } catch {
          w = 0;
        }
        if (!w) w = (v.length - 1) * 13.4 + 6.5;
        pc.setAttribute("x", (42 + w + 6).toFixed(1));
        bb.setAttribute("x", (42 + w + 6 + 74 + 14).toFixed(1));
        bc.setAttribute("x", (42 + w + 6 + 74 + 14 + 33.5).toFixed(1));
      }
      const o = (b * out).toFixed(3);
      bb.setAttribute("opacity", o);
      bc.setAttribute("opacity", o);
    }

    let raf = 0;
    let t0 = 0;
    let running = false;
    let io: IntersectionObserver | null = null;

    function frame(ms: number) {
      if (!t0) t0 = ms;
      render(((ms - t0) / 1000) % T);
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

    const prefersReducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (prefersReducedMotion) {
      render(7);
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
      if (io) io.disconnect();
      root.innerHTML = "";
    };
  }, [title, value, badge, loop, uniqueReactId, className]);

  return <div ref={containerRef} className={`relative ${className}`} />;
}
