"use client";

import React, { useEffect, useRef } from "react";

interface AuditIsometricScanProps {
  onComplete?: () => void;
}

export function AuditIsometricScan({ onComplete }: AuditIsometricScanProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const onCompleteRef = useRef(onComplete);

  useEffect(() => {
    onCompleteRef.current = onComplete;
  }, [onComplete]);

  useEffect(() => {
    const target = containerRef.current;
    if (!target) return;

    /* ── isometric camera: x runs right-down, y runs left-down, z is up ──── */
    const C = Math.cos(Math.PI / 6);
    const CF = C.toFixed(4);
    const iso = (x: number, y: number, z = 0): [number, number] => [
      (x - y) * C,
      (x + y) * 0.5 - z,
    ];
    const R = (v: number) => Math.round(v * 100) / 100;
    const P = (p: [number, number]) => `${R(p[0])},${R(p[1])}`;
    const pts = (a: [number, number][]) => a.map(P).join(" ");
    const quad = (x: number, y: number, w: number, d: number, z: number): [number, number][] => [
      iso(x, y, z),
      iso(x + w, y, z),
      iso(x + w, y + d, z),
      iso(x, y + d, z),
    ];
    const poly = (a: [number, number][], cls: string) =>
      `<polygon class="${cls}" points="${pts(a)}"/>`;
    const flat = (x: number, y: number, z: number) => {
      const [e, f] = iso(x, y, z);
      return `matrix(${CF} .5 -${CF} .5 ${R(e)} ${R(f)})`;
    };
    const slab = (x: number, y: number, w: number, d: number, z: number, h: number, k: string) => {
      const t = z + h;
      return (
        poly(
          [iso(x + w, y, z), iso(x + w, y + d, z), iso(x + w, y + d, t), iso(x + w, y, t)],
          k + " r"
        ) +
        poly(
          [iso(x, y + d, z), iso(x + w, y + d, z), iso(x + w, y + d, t), iso(x, y + d, t)],
          k + " l"
        ) +
        poly(quad(x, y, w, d, t), k + " t")
      );
    };
    const chamfer = (x: number, y: number, w: number, d: number, z: number, c: number): [number, number][] =>
      [
        [x + c, y],
        [x + w - c, y],
        [x + w, y + c],
        [x + w, y + d - c],
        [x + w - c, y + d],
        [x + c, y + d],
        [x, y + d - c],
        [x, y + c],
      ].map((p) => iso(p[0], p[1], z));

    /* ── world ────────────────────────────────────────────────────────────── */
    const W = 240,
      D = 200; // the page
    const PAGE_TOP = 4.6; // top face of the page
    const CX = W / 2,
      CY = D / 2,
      CS = 72; // chip centre and size
    const ZC = 168,
      CH = 7; // chip bottom and thickness

    /* regions the model "finds": box in page units, and the label on its tag */
    const REGIONS = [
      { x: 11, y: 18, w: 160, h: 31, tag: "TITLE" },
      { x: 11, y: 55, w: 108, h: 54, tag: "FIELDS" },
      { x: 126, y: 55, w: 103, h: 58, tag: "FIGURE" },
      { x: 11, y: 115, w: 218, h: 36, tag: "CLAUSES" },
      { x: 11, y: 157, w: 90, h: 35, tag: "TABLE" },
      { x: 116, y: 154, w: 113, h: 40, tag: "SIGNATURE" },
    ];

    /* timeline, seconds. Faster 5.0s loop that closes cleanly */
    const SW0 = 0.3,
      SW1 = 3.9,
      FADE0 = 4.4,
      TOTAL = 5.0;

    const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
    const lerp = (a: number, b: number, u: number) => a + (b - a) * u;
    const smooth = (u: number) => u * u * (3 - 2 * u);

    /* Aeqi official brand mark (isometric stacked prism) scaled to fit the scanner top */
    const LOGO = `<g transform="scale(0.088) translate(-511.5, -493.25)" fill="none" stroke="var(--navy)" stroke-width="42" stroke-linecap="round" stroke-linejoin="round">
        <path d="M511.5 331.5L707 439L511.5 555.5L316 439Z" fill="#ffffff" fill-opacity=".3" />
        <path d="M316 538L511.5 655L707 538" />
      </g>`;

    /* ── markup ───────────────────────────────────────────────────────────── */
    const VW = 470,
      VH = 410,
      OX = 218,
      OY = 141;
    const uid = Math.random().toString(36).substring(2, 8);
    const u = (s: string) => `ae-${uid}-${s}`;

    const defs = `<defs>
      <linearGradient id="${u("glow")}" cx=".3" cy=".1" r=".8">
        <stop offset="0" stop-color="#fff" stop-opacity=".4"/>
        <stop offset="1" stop-color="#fff" stop-opacity="0"/>
      </linearGradient>
      <filter id="${u("blur")}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="12"/></filter>
      <filter id="${u("blur2")}" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="5"/></filter>
      <linearGradient id="${u("wake")}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4f8fe0" stop-opacity="0"/><stop offset="1" stop-color="#4f8fe0" stop-opacity=".3"/></linearGradient>
      <linearGradient id="${u("sheet")}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fb0f0" stop-opacity=".42"/><stop offset="1" stop-color="#7fb0f0" stop-opacity=".14"/></linearGradient>
      <linearGradient id="${u("fig")}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#a5c6f2"/><stop offset="1" stop-color="#c9ddf7"/></linearGradient>
    </defs>`;

    const shadow = `<g filter="url(#${u("blur")})" opacity=".24"><polygon fill="#1d4e8f" points="${pts(quad(-4, 8, W + 16, D + 22, -6))}"/></g>
      <g filter="url(#${u("blur2")})" opacity=".14"><polygon fill="#1d4e8f" points="${pts(quad(CX - 30, CY - 26, 64, 64, PAGE_TOP))}"/></g>`;

    /* the back sheet peeks out below the page */
    const back =
      slab(7, 9, W, D, 0, 1.6, "paper2") +
      `<g transform="${flat(7, 9, 1.7)}" fill="#d3d9e4"><rect x="20" y="${D - 12}" width="60" height="2.4" rx="1.2"/><circle cx="9" cy="${D - 11}" r="1.5"/></g>`;

    /* the page and what is printed on it */
    const rows = [
      ["PARTY", "Dean &amp; Co. Ltd"],
      ["REF NO.", "AG-2041-87"],
      ["TERM", "24 months"],
      ["CITY", "Mumbai"],
    ];
    let ink = "";
    ink += `<text x="190" y="14" font-size="5.2" font-weight="700" style="fill:var(--accent)">04-12-25</text>
      <rect x="16" y="23" width="150" height="5" rx="1" fill="#9aa1ab"/>
      <rect x="16" y="34" width="196" height="2.2" rx="1" fill="#d5d8de"/><rect x="16" y="41" width="168" height="2.2" rx="1" fill="#d5d8de"/>`;
    rows.forEach(([a, b], i) => {
      const y = 63 + i * 12;
      ink += `<text x="16" y="${y}" font-size="4.6" style="fill:#98a2b3">${a}</text>
        <text x="52" y="${y}" font-size="5.6" style="fill:#5d6f88">${b}</text>
        <rect x="50" y="${y + 2.4}" width="64" height=".6" fill="#cfd4dc"/>`;
    });
    ink += `<rect x="130" y="59" width="95" height="50" rx="2.5" fill="url(#${u("fig")})"/>
      <text x="136" y="68" font-size="4.4" style="fill:#5a7eb6">FIG. 2 — EXHIBIT</text>
      <g fill="#7ea8e6"><rect x="138" y="92" width="10" height="12" rx="1"/><rect x="153" y="84" width="10" height="20" rx="1"/><rect x="168" y="88" width="10" height="16" rx="1"/><rect x="183" y="76" width="10" height="28" rx="1"/><rect x="198" y="82" width="10" height="22" rx="1"/></g>
      <rect x="136" y="105" width="82" height=".7" fill="#7ea8e6"/>`;
    [[118, 208], [126, 198], [134, 208], [142, 150]].forEach(([y, w]) => {
      ink += `<rect x="16" y="${y}" width="${w}" height="2.4" rx="1.1" fill="#d3d7dd"/>`;
    });
    [[160, 38, 42], [167.5, 34, 46], [175, 40, 40], [182.5, 30, 50]].forEach(([y, a, b], i) => {
      ink += `<rect x="16" y="${y}" width="${a}" height="5" rx="1" fill="${i % 2 ? "#dde0e5" : "#cfd3d9"}"/><rect x="${16 + a + 2}" y="${y}" width="${b}" height="5" rx="1" fill="${i % 2 ? "#dde0e5" : "#cfd3d9"}"/>`;
    });
    ink += `<rect x="122" y="160" width="86" height="26" rx="2" fill="#e8f0fb" stroke="#bcd2f1" stroke-width=".6"/>
      <path d="M130 178c4-14 7 3 11-5s5 9 9 1 4-7 8 1 6 3 10-4 6 5 11 1 5-6 9-2" fill="none" stroke="var(--navy)" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round"/>
      <rect x="130" y="181.5" width="70" height=".6" fill="#8fa9cf"/>
      <circle cx="211" cy="172" r="11" fill="none" stroke="var(--accent)" stroke-width="1.3"/>
      <circle cx="211" cy="172" r="7.6" fill="none" stroke="var(--accent)" stroke-width=".9" stroke-dasharray="1.6 1.4"/>
      <circle cx="211" cy="172" r="2.2" fill="var(--accent)"/>
      <g fill="#d3d8df"><rect x="3" y="58" width="9" height="3.4" rx="1.7"/><rect x="3" y="146" width="9" height="3.4" rx="1.7"/><circle cx="7.5" cy="100" r="1.6"/><circle cx="7.5" cy="188" r="1.6"/></g>`;

    /* detection boxes: corner ticks, tint, and a tag */
    const boxes = REGIONS.map((r, i) => {
      const k = 7,
        tw = r.tag.length * 3.3 + 7;
      return `<g data-box="${i}" opacity="0">
        <rect x="${r.x}" y="${r.y}" width="${r.w}" height="${r.h}" rx="2" fill="var(--deep)" fill-opacity=".07" stroke="var(--deep)" stroke-width=".8"/>
        <path d="M${r.x} ${r.y + k}V${r.y}H${r.x + k}M${r.x + r.w - k} ${r.y}H${r.x + r.w}V${r.y + k}M${r.x + r.w} ${r.y + r.h - k}V${r.y + r.h}H${r.x + r.w - k}M${r.x + k} ${r.y + r.h}H${r.x}V${r.y + r.h - k}" fill="none" stroke="var(--deep)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
        <rect x="${r.x}" y="${r.y - 8}" width="${tw}" height="7.4" rx="1.6" fill="var(--deep)"/>
        <text class="tg" x="${r.x + 3.5}" y="${r.y - 2.9}" font-size="4.5" font-weight="700">${r.tag}</text></g>`;
    }).join("");

    const page =
      slab(0, 0, W, D, 3, 1.6, "paper") +
      `<g transform="${flat(0, 0, PAGE_TOP + 0.1)}">${ink}<rect data-wake x="0" y="0" width="${W}" height="0" fill="url(#${u("wake")})"/>${boxes}</g>`;

    /* four light rails from the chip's corners to the page's corners */
    const rails = [[-1, -1, 0, 0], [1, -1, W, 0], [1, 1, W, D], [-1, 1, 0, D]]
      .map(() => '<line class="rail"/>')
      .join("");

    /* the light curtain and the scan line on the paper */
    const curtain = `<polygon data-curtain class="curtain" fill="url(#${u("sheet")})"/>`;
    const beam = `<g data-beam opacity="0">
      <polygon fill="#6aa3ea" fill-opacity=".2" points="${pts(quad(0, -6, W, 12, PAGE_TOP + 0.25))}"/>
      <polygon fill="#fff" fill-opacity=".92" stroke="#3f86d8" stroke-width=".9" stroke-linejoin="round" points="${pts(quad(0, -1.1, W, 2.2, PAGE_TOP + 0.4))}"/></g>`;

    /* the chip */
    const top = ZC + CH;
    const chip = `<g data-chip>
      ${slab(CX - CS / 2, CY - CS / 2, CS, CS, ZC, CH, "chip")}
      <polygon class="ring" points="${pts(quad(CX - CS / 2 + 3, CY - CS / 2 + 3, CS - 6, CS - 6, top + 0.15))}"/>
      <polygon class="inset" points="${pts(chamfer(CX - 26, CY - 26, 52, 52, top + 0.3, 5))}"/>
      <g transform="${flat(CX, CY, top + 0.5)}"><g data-logo>${LOGO}</g></g></g>`;

    target.innerHTML = `
      <style>
        .ae-scan {
          display: block;
          width: 100%;
          height: auto;
          max-height: 100%;
          --edge: #1d4e8f;
          --accent: #4a8fdc;
          --deep: #2a63b0;
          --navy: #1f4a8a;
          --ink: #1b4373;
          font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
        }
        .ae-scan text { fill: var(--ink); }
        .ae-scan .tg { fill: #fff; }
        .ae-scan .paper, .ae-scan .paper2 { stroke: #aebbd0; stroke-width: .6; stroke-linejoin: round; }
        .ae-scan .paper.t { fill: #f7f7f4; }
        .ae-scan .paper.r { fill: #e1e5ec; }
        .ae-scan .paper.l { fill: #d0d7e3; }
        .ae-scan .paper2.t { fill: #eef3fb; }
        .ae-scan .paper2.r { fill: #d4dff0; }
        .ae-scan .paper2.l { fill: #c4d3ea; }
        .ae-scan .chip { stroke: #7f9cc6; stroke-width: .7; stroke-linejoin: round; }
        .ae-scan .chip.t { fill: #fff; }
        .ae-scan .chip.r { fill: #cfdcf1; }
        .ae-scan .chip.l { fill: #e3ebf8; }
        .ae-scan .ring { fill: none; stroke: #b6c8e4; stroke-width: .7; }
        .ae-scan .inset { fill: #8db3ee; stroke: var(--edge); stroke-width: .8; stroke-linejoin: round; }
        .ae-scan .rail { stroke: #3f7fd6; stroke-width: .9; stroke-opacity: .7; }
        .ae-scan .curtain { stroke: #3f7fd6; stroke-width: .8; stroke-opacity: .6; stroke-linejoin: round; }
      </style>
      <svg class="ae-scan" viewBox="0 0 ${VW} ${VH}" role="img" aria-label="A model scans a document from top to bottom, finding its title, fields, figures, clauses, table and signature.">
        ${defs}
        <g transform="translate(${OX} ${OY})">
          ${shadow}${back}${page}${rails}${curtain}${beam}${chip}
        </g>
      </svg>
    `;

    const svg = target.querySelector("svg")!;
    const $ = (s: string) => svg.querySelector(s);
    const $$ = (s: string) => [...svg.querySelectorAll(s)];
    const beamEl = $("[data-beam]") as SVGElement | null;
    const wakeEl = $("[data-wake]") as SVGElement | null;
    const curtainEl = $("[data-curtain]") as SVGElement | null;
    const chipEl = $("[data-chip]") as SVGElement | null;
    const logoEl = $("[data-logo]") as SVGElement | null;
    const railsEls = $$(".rail") as SVGLineElement[];
    const boxesEls = $$("[data-box]") as SVGElement[];
    const corners = [
      [-1, -1, 0, 0],
      [1, -1, W, 0],
      [1, 1, W, D],
      [-1, 1, 0, D],
    ];
    const set = (el: Element | null, k: string, v: string | number) => {
      if (el) el.setAttribute(k, typeof v === "number" ? R(v).toString() : v);
    };

    function frame(t: number) {
      /* the sweep: top edge to bottom edge, softly eased at both ends */
      const u = clamp((t - SW0) / (SW1 - SW0));
      const yb = lerp(u, smooth(u), 0.45) * D;
      const bo = clamp((t - 0.1) / 0.4) * (1 - clamp((t - SW1) / 0.45));
      set(beamEl, "transform", `translate(${R(-yb * C)} ${R(yb * 0.5)})`);
      set(beamEl, "opacity", bo);
      set(
        curtainEl,
        "points",
        pts([
          iso(CX - 34, CY, ZC + 2),
          iso(CX + 34, CY, ZC + 2),
          iso(W, yb, PAGE_TOP + 0.4),
          iso(0, yb, PAGE_TOP + 0.4),
        ])
      );
      set(curtainEl, "opacity", bo);

      /* a soft blue wake trails behind the line */
      const y0 = Math.max(0, yb - 50);
      set(wakeEl, "y", y0);
      set(wakeEl, "height", Math.max(0, yb - y0));
      set(wakeEl, "opacity", bo);

      /* the chip hovers; its rails follow it. sin of a whole turn per loop, so it closes */
      const dz = 3 * Math.sin((2 * Math.PI * t) / TOTAL);
      set(chipEl, "transform", `translate(0 ${R(-dz)})`);
      corners.forEach(([sx, sy, px, py], i) => {
        const a = iso(CX + (sx * CS) / 2, CY + (sy * CS) / 2, ZC + dz),
          b = iso(px, py, PAGE_TOP + 0.3);
        set(railsEls[i], "x1", a[0]);
        set(railsEls[i], "y1", a[1]);
        set(railsEls[i], "x2", b[0]);
        set(railsEls[i], "y2", b[1]);
      });
      set(logoEl, "opacity", 0.82 + 0.18 * Math.sin((2 * Math.PI * 3 * t) / TOTAL));

      /* each region snaps into its box as the line crosses its top edge; all fade together at the end */
      const out = 1 - clamp((t - FADE0) / (TOTAL - FADE0 - 0.1));
      boxesEls.forEach((b, i) => set(b, "opacity", clamp((yb - REGIONS[i].y + 2) / 9) * out));
    }

    let raf = 0,
      t0 = 0,
      running = false,
      currentTime = 0,
      completedOnce = false;

    const tick = (now: number) => {
      if (!running) return;
      const elapsed = (now - t0) / 1000;
      if (elapsed >= TOTAL && !completedOnce) {
        completedOnce = true;
        onCompleteRef.current?.();
      }
      currentTime = elapsed % TOTAL;
      frame(currentTime);
      raf = requestAnimationFrame(tick);
    };

    const run = () => {
      if (running) return;
      running = true;
      t0 = performance.now() - currentTime * 1000;
      raf = requestAnimationFrame(tick);
    };

    const stop = () => {
      running = false;
      cancelAnimationFrame(raf);
    };

    const still =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    frame(still ? 7.9 : 0);

    let io: IntersectionObserver | null = null;
    if (!still) {
      io =
        "IntersectionObserver" in window
          ? new IntersectionObserver((entries) => {
              if (entries[0].isIntersecting) {
                run();
              } else {
                stop();
              }
            })
          : null;
      if (io) io.observe(target);
      else run();
    }

    return () => {
      stop();
      if (io) io.disconnect();
      target.innerHTML = "";
    };
  }, []);

  return (
    <div
      ref={containerRef}
      className="relative flex h-full w-full items-center justify-center overflow-hidden"
      style={{ minHeight: "360px" }}
    />
  );
}
