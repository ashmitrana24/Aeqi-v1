"use client";

import React, { useEffect, useRef } from "react";

interface VerifyIsometricScanProps {
  onComplete?: () => void;
}

export function VerifyIsometricScan({ onComplete }: VerifyIsometricScanProps) {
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
    const P2 = (p: [number, number]) => `${R(p[0])},${R(p[1])}`;
    const pts = (a: [number, number][]) => a.map(P2).join(" ");
    const quad = (x: number, y: number, w: number, d: number, z: number): [number, number][] => [
      iso(x, y, z),
      iso(x + w, y, z),
      iso(x + w, y + d, z),
      iso(x, y + d, z),
    ];
    const poly = (a: [number, number][], cls: string) =>
      `<polygon class="${cls}" points="${pts(a)}"/>`;
    /* lays 2D content (x right, y down) on the horizontal plane z */
    const flat = (x: number, y: number, z: number) => {
      const [e, f] = iso(x, y, z);
      return `matrix(${CF} .5 -${CF} .5 ${R(e)} ${R(f)})`;
    };
    /* a solid box: the two visible sides plus the top */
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

    /* ── world ────────────────────────────────────────────────────────────── */
    const BW = 172; // belt width (y)
    const PY = 8,
      PW = 156,
      PL = 220; // a page sits on the belt: margin, width, length
    const PITCH = 260,
      NPG = 4,
      SLAT = 20; // page spacing along x, pages in the pool, belt slat spacing
    const GX0 = -14,
      GT = 28,
      GH = 100; // glass gate: start x, thickness, height
    const EXITX = GX0 + GT; // marks start to appear as a mark crosses this x
    const XMIN = -640; // pool wraps at x = XMIN + NPG*PITCH, both ends off-screen
    const TOTAL = 5.0; // was 10.0s -> now 5.0s for brisk, responsive sequence flow

    /* what the model flags, per page design. u runs along the page, v across it. */
    interface FlagItem {
      u: number;
      v: number;
      w: number;
      h: number;
      tag: string;
      below?: boolean;
    }

    const FLAGS: FlagItem[][] = [
      [
        { u: 50, v: 42, w: 62, h: 10, tag: "DATE ALTERED" },
        { u: 159, v: 102, w: 49, h: 11, tag: "AMOUNT MISMATCH", below: true },
        { u: 11, v: 123, w: 99, h: 30, tag: "SIGNATURE FORGED" },
      ],
      [
        { u: 11, v: 63, w: 168, h: 11, tag: "FONT MISMATCH" },
        { u: 55, v: 79, w: 37, h: 10, tag: "TEXT EDITED", below: true },
        { u: 161, v: 108, w: 38, h: 40, tag: "STAMP INVALID" },
      ],
    ];

    const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
    const smooth = (u: number) => u * u * (3 - 2 * u);
    const mod = (a: number, n: number) => ((a % n) + n) % n;

    /* Official Aeqi brand mark (isometric stacked prism) scaled for the gate's vertical face */
    const LOGO = `<g transform="scale(0.08) translate(-511.5, -493.25)" fill="none" stroke="var(--navy)" stroke-width="40" stroke-linecap="round" stroke-linejoin="round">
        <path d="M511.5 331.5L707 439L511.5 555.5L316 439Z" fill="#ffffff" fill-opacity=".35" />
        <path d="M316 538L511.5 655L707 538" />
      </g>`;

    /* ── what is printed on each page design ──────────────────────────────── */
    const bar = (u: number, v: number, w: number, h = 2.4, f = "#d5d8de") =>
      `<rect x="${u}" y="${v}" width="${w}" height="${h}" rx="1.1" fill="${f}"/>`;
    const txt = (u: number, v: number, s: string, len: number, o = "") =>
      `<text x="${u}" y="${v}" font-size="5.2" textLength="${len}" lengthAdjust="spacingAndGlyphs" style="fill:#6c7b92" ${o}>${s}</text>`;
    const head =
      bar(14, 12, 110, 6, "#9aa1ab") +
      bar(14, 24, 176, 2.4) +
      bar(14, 30, 150, 2.4) +
      `<text x="164" y="17" font-size="5" font-weight="700" style="fill:var(--accent)">No. 2041-87</text>`;
    const sigBox = (x: number) =>
      `<rect x="${x}" y="126" width="92" height="24" rx="2" fill="#eef3fb" stroke="#c3d4ee" stroke-width=".6"/>
      <path d="M${x + 8} 142c4-14 7 3 11-5s5 9 9 1 4-7 8 1 6 3 10-4 6 5 11 1 5-6 9-2 5 3 8-1" fill="none" stroke="var(--navy)" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round"/>
      <rect x="${x + 8}" y="145" width="70" height=".6" fill="#8fa9cf"/>`;
    const stamp = (u: number, v: number) =>
      `<circle cx="${u}" cy="${v}" r="14" fill="none" stroke="var(--accent)" stroke-width="1.4"/>
      <circle cx="${u}" cy="${v}" r="10.2" fill="none" stroke="var(--accent)" stroke-width=".9" stroke-dasharray="1.8 1.5"/>
      <circle cx="${u}" cy="${v}" r="3" fill="var(--accent)"/>`;

    const INK = [
      /* design A: a lease with a date, a table with a total, and a signature */
      head +
        txt(14, 48, "EFFECTIVE", 30) +
        txt(54, 48, "12/03/2024", 40) +
        bar(52, 50.6, 56, 0.6, "#cfd4dc") +
        txt(14, 58, "PARTY", 22) +
        txt(54, 58, "Dean &amp; Co. Ltd", 52) +
        bar(52, 60.6, 56, 0.6, "#cfd4dc") +
        bar(14, 66, 196) +
        bar(14, 72, 180) +
        bar(14, 80, 192, 5, "#e7eaef") +
        bar(16, 89.5, 78) +
        txt(168, 92.4, "1,50,000", 28, 'text-anchor="start"') +
        bar(16, 96.5, 62) +
        txt(168, 99.4, "3,00,000", 28) +
        bar(16, 104.5, 40, 2.4, "#9aa1ab") +
        txt(166, 108, "5,40,000", 32, 'font-weight="700"') +
        bar(14, 101.6, 192, 0.6, "#cfd4dc") +
        sigBox(14) +
        stamp(160, 138) +
        `<g fill="#d3d8df"><rect x="3" y="58" width="6" height="3.4" rx="1.7"/><circle cx="6" cy="100" r="1.4"/><circle cx="6" cy="146" r="1.4"/></g>`,
      /* design B: a clause set with a font that doesn't match, an edited figure, and a stamp */
      head +
        txt(14, 43, "The Lessee shall remit the monthly sum on or before", 156) +
        txt(14, 49.5, "the fifth day of every calendar month, in full.", 140) +
        `<text x="14" y="69" font-size="6.4" font-style="italic" textLength="156" lengthAdjust="spacingAndGlyphs" style="fill:#5f6f86;font-family:Georgia,'Times New Roman',serif">subject to a grace period of fifteen days (15).</text>` +
        txt(14, 86, "Rent payable:", 40) +
        `<text x="56" y="86.9" font-size="5.6" font-weight="700" textLength="34" lengthAdjust="spacingAndGlyphs" style="fill:#4a5870">Rs. 54,000</text>` +
        txt(96, 86, "per month, in advance.", 62) +
        bar(14, 102, 196) +
        bar(14, 108, 170) +
        bar(14, 114, 120) +
        sigBox(14)
          .replace(/y="126"/, 'y="124"')
          .replace(/M(\d+) 142/, "M$1 140")
          .replace(/y="145"/, 'y="143"') +
        stamp(180, 128) +
        `<g fill="#d3d8df"><rect x="3" y="58" width="6" height="3.4" rx="1.7"/><circle cx="6" cy="100" r="1.4"/><circle cx="6" cy="146" r="1.4"/></g>`,
    ];

    /* red marks, drawn on a page when the model has flagged it */
    const markSvg = (f: FlagItem, i: number) => {
      const k = 6,
        tw = f.tag.length * 3.45 + 8,
        ty = f.below ? f.v + f.h + 1.8 : f.v - 8.6;
      return `<g data-mark="${i}" opacity="0">
        <rect x="${f.u}" y="${f.v}" width="${f.w}" height="${f.h}" rx="2" fill="var(--flag)" fill-opacity=".1"/>
        <rect data-draw x="${f.u}" y="${f.v}" width="${f.w}" height="${f.h}" rx="2" fill="none" stroke="var(--flag)" stroke-width=".9" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1"/>
        <path d="M${f.u} ${f.v + k}V${f.v}H${f.u + k}M${f.u + f.w - k} ${f.v}H${f.u + f.w}V${f.v + k}M${f.u + f.w} ${f.v + f.h - k}V${f.v + f.h}H${f.u + f.w - k}M${f.u + k} ${f.v + f.h}H${f.u}V${f.v + f.h - k}" fill="none" stroke="var(--flag)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
        <rect x="${f.u}" y="${R(ty)}" width="${R(tw)}" height="7.4" rx="1.6" fill="var(--flag)"/>
        <text class="tg" x="${f.u + 4}" y="${R(ty + 5.2)}" font-size="4.6" font-weight="700">${f.tag}</text></g>`;
    };

    /* ── markup ───────────────────────────────────────────────────────────── */
    const VW = 560,
      VH = 560,
      OX = 352,
      OY = 233;
    const uid = Math.random().toString(36).substring(2, 8);
    const u = (s: string) => `av-${uid}-${s}`;

    const defs = `<defs>
      <filter id="${u("blur")}" x="-10%" y="-40%" width="120%" height="180%"><feGaussianBlur stdDeviation="12"/></filter>
    </defs>`;

    const shadow = `<g filter="url(#${u("blur")})" opacity=".24"><polygon fill="#1d4e8f" points="${pts(quad(-700, -2, 1320, BW + 22, -30))}"/></g>`;

    /* the belt: body, back and front rails with screws, and slats that move with the pages */
    const BX = -700,
      BL = 1320;
    const belt =
      slab(BX, 0, BL, BW, -10, 10, "belt") +
      `<path data-slats class="slat" fill="none"/>` +
      slab(BX, -4, BL, 4, 0, 3.2, "rail");
    const rail = slab(BX, BW, BL, 4, 0, 3.2, "rail");
    let screws = "";
    for (let x = -330; x < 470; x += 40) {
      const a = iso(x, BW + 4, 1.9);
      screws += `<circle cx="${R(a[0])}" cy="${R(a[1] + 0.5)}" r=".9" class="screw"/>`;
    }

    /* the pages */
    const PAGES = Array.from({ length: NPG }, (_, k) => {
      const d = k % 2;
      return `<g data-page="${k}">${slab(0, PY, PL, PW, 0.6, 1.8, "paper")}
        <g transform="${flat(0, PY, 2.5)}">${INK[d]}${FLAGS[d].map(markSvg).join("")}</g></g>`;
    }).join("");

    /* the gate: two feet, a glass block, a scan line on the belt, the logo on the big face */
    const foot = (y: number) => slab(GX0 - 4, y, GT + 8, 14, -10, 24, "foot");
    const scan = `<g data-scan>
      <polygon fill="#6aa3ea" fill-opacity=".22" points="${pts(quad(GX0 + GT / 2 - 7, 0, 14, BW, 2.6))}"/>
      <polygon fill="#fff" fill-opacity=".95" stroke="#3f86d8" stroke-width=".9" stroke-linejoin="round" points="${pts(quad(GX0 + GT / 2 - 1.3, 0, 2.6, BW, 2.9))}"/></g>`;
    const gy0 = -16,
      gy1 = BW + 16,
      gz0 = -10;
    const bigFace = (inset: number, z0: number, z1: number) => [
      iso(EXITX, gy0 + inset, z0),
      iso(EXITX, gy1 - inset, z0),
      iso(EXITX, gy1 - inset, z1),
      iso(EXITX, gy0 + inset, z1),
    ];
    const [lx, ly] = iso(EXITX, BW / 2, GH / 2 - 4);
    const glass =
      slab(GX0, gy0, GT, gy1 - gy0, gz0, GH - gz0, "gl") +
      `<polygon class="glin" points="${pts(bigFace(9, gz0 + 9, GH - 9))}"/>
       <g transform="matrix(${-CF} .5 0 1 ${R(lx)} ${R(ly)}) scale(2.3)" style="--navy:#5b97e0"><g opacity=".85">${LOGO}</g></g>`;

    target.innerHTML = `
      <style>
        .av {
          display: block;
          width: 100%;
          height: auto;
          max-height: 100%;
          --edge: #1d4e8f;
          --accent: #4a8fdc;
          --navy: #1f4a8a;
          --ink: #1b4373;
          --flag: #e5484d;
          font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
        }
        .av text { fill: var(--ink); }
        .av .tg { fill: #fff; }
        .av .paper { stroke: #aebbd0; stroke-width: .6; stroke-linejoin: round; }
        .av .paper.t { fill: #f7f7f4; }
        .av .paper.r { fill: #e1e5ec; }
        .av .paper.l { fill: #d0d7e3; }
        .av .belt, .av .rail, .av .foot { stroke: #92a9cf; stroke-width: .7; stroke-linejoin: round; }
        .av .belt.t { fill: #d7e4f7; }
        .av .belt.r { fill: #b9cbe8; }
        .av .belt.l { fill: #c6d6ee; }
        .av .rail.t { fill: #f1f5fc; }
        .av .rail.r { fill: #c7d6ee; }
        .av .rail.l { fill: #dbe5f5; }
        .av .foot.t { fill: #fff; }
        .av .foot.r { fill: #c9d8ef; }
        .av .foot.l { fill: #e0e8f6; }
        .av .slat { stroke: #a9bfe2; stroke-width: 1; }
        .av .screw { fill: #8fa6cf; }
        .av .gl { stroke: #8fb0e0; stroke-width: .9; stroke-linejoin: round; }
        .av .gl.t { fill: #fff; fill-opacity: .62; }
        .av .gl.r { fill: #e4eefd; fill-opacity: .5; }
        .av .gl.l { fill: #cadcf8; fill-opacity: .42; }
        .av .glin { fill: none; stroke: #9ebbe6; stroke-width: .8; stroke-linejoin: round; }
      </style>
      <svg class="av" viewBox="0 0 ${VW} ${VH}" role="img" aria-label="Contracts ride a conveyor through a scanner. Errors such as altered dates, mismatched amounts, forged signatures and invalid stamps are marked in red as each page comes out.">
        ${defs}
        <g transform="translate(${OX} ${OY})">
          ${shadow}${foot(gy0)}${belt}${PAGES}${rail}${screws}${foot(BW + 2)}${scan}${glass}
        </g>
      </svg>
    `;

    const svg = target.querySelector("svg")!;
    const $ = (s: string) => svg.querySelector(s);
    const $$ = (s: string) => [...svg.querySelectorAll(s)];
    const slats = $("[data-slats]") as SVGPathElement | null;
    const scanEl = $("[data-scan]") as SVGElement | null;
    const pages = $$("[data-page]").map((el, k) => ({
      el,
      marks: $$(`[data-page="${k}"] [data-mark]`).map((m, i) => ({
        g: m as SVGElement,
        draw: m.querySelector("[data-draw]") as SVGElement | null,
        cx: FLAGS[k % 2][i].u + FLAGS[k % 2][i].w / 2,
      })),
    }));

    const set = (el: Element | null, k: string, v: string | number) => {
      if (el) el.setAttribute(k, typeof v === "number" ? R(v).toString() : v);
    };

    function frame(t: number) {
      const adv = (t / TOTAL) * 2 * PITCH; // belt travel; 2 pitches per loop

      /* belt slats slide with the pages (the slat spacing divides the loop distance) */
      let d = "";
      for (let n = -17; n <= 24; n++) {
        const x = n * SLAT + mod(adv, SLAT),
          a = iso(x, 0, 0.05),
          b = iso(x, BW, 0.05);
        d += `M${P2(a)}L${P2(b)}`;
      }
      set(slats, "d", d);

      pages.forEach((pg, k) => {
        const x = XMIN + mod(k * PITCH + adv - XMIN, NPG * PITCH);
        set(pg.el, "transform", `translate(${R(x * C)} ${R(x * 0.5)})`);
        /* a mark draws on as soon as it clears the far side of the gate */
        pg.marks.forEach((m) => {
          const p = clamp((x + m.cx - EXITX) / 34);
          set(m.g, "opacity", smooth(clamp(p * 2)));
          set(m.draw, "stroke-dashoffset", 1 - smooth(p));
        });
      });

      set(scanEl, "opacity", 0.78 + 0.22 * Math.sin((2 * Math.PI * 5 * t) / TOTAL));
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
    frame(still ? 2.4 : 0);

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
