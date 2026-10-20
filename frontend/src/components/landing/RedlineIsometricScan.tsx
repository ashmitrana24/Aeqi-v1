"use client";

import React, { useEffect, useRef } from "react";

interface RedlineIsometricScanProps {
  onComplete?: () => void;
}

export const REDLINE_ANIMATION_DURATION = 13;

export function RedlineIsometricScan({ onComplete }: RedlineIsometricScanProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const onCompleteRef = useRef(onComplete);

  useEffect(() => {
    onCompleteRef.current = onComplete;
  }, [onComplete]);

  useEffect(() => {
    const target = containerRef.current;
    if (!target) return;

    /* ── isometric camera: x runs right-down, y runs left-down, z is up. The camera looks along (1,1,1). ── */
    const C = Math.cos(Math.PI / 6);
    const CF = C.toFixed(4);
    const iso = (x: number, y: number, z = 0): [number, number] => [(x - y) * C, (x + y) * 0.5 - z];
    const R = (v: number) => Math.round(v * 100) / 100;
    const P2 = (p: [number, number]) => `${R(p[0])},${R(p[1])}`;
    const pts = (a: [number, number][]) => a.map(P2).join(" ");
    const quad = (x: number, y: number, w: number, d: number, z: number): [number, number][] => [
      iso(x, y, z),
      iso(x + w, y, z),
      iso(x + w, y + d, z),
      iso(x, y + d, z),
    ];
    const poly = (a: [number, number][], cls: string, extra = "") => `<polygon class="${cls}" ${extra} points="${pts(a)}"/>`;
    /* lays 2D content (x right, y down) on the horizontal plane z; local (0,0) maps to world (x,y) */
    const flat = (x: number, y: number, z: number) => {
      const [e, f] = iso(x, y, z);
      return `matrix(${CF} .5 -${CF} .5 ${R(e)} ${R(f)})`;
    };
    const box = (x: number, y: number, z: number, w: number, d: number, h: number, k: string, tf = "") => {
      const t = z + h;
      return (
        poly([iso(x + w, y, z), iso(x + w, y + d, z), iso(x + w, y + d, t), iso(x + w, y, t)], k + " r") +
        poly([iso(x, y + d, z), iso(x + w, y + d, z), iso(x + w, y + d, t), iso(x, y + d, t)], k + " l") +
        poly(quad(x, y, w, d, t), k + " t", tf)
      );
    };
    const mv = (dx: number, dy: number, dz: number) => {
      const p = iso(dx, dy, dz);
      return `translate(${R(p[0])} ${R(p[1])})`;
    };

    /* ── world ────────────────────────────────────────────────────────────── */
    const TW = 250, TD = 180, ZT = 14;                    // light table: size and top height
    const SHX = 20, SHY = 17, SW = 210, SH = 146;         // where the sheets sit on it, and their size
    const ZP = ZT + 1.6, ZG = ZP + 0.1, GT = 3;           // paper top; glass sheet bottom and thickness
    const LIFT = 70;                                      // how high the amended sheet hovers
    const HOME = { x: -70, y: 96 };                       // the gantry parks off the table, out of the way
    const PEN_UP = 24;                                    // how far the pen lifts
    const TOTAL = REDLINE_ANIMATION_DURATION;             // loop length, seconds

    /* what the amendment changed: three terms (struck out, new term written above) and one rider.
       u runs along the page, v down it; `b` is the text baseline of the row. */
    const ROWS = [
      { b: 48, label: "1. Payment due",   old: "Net 30 days",        now: "Net 90 days",       tag: "TERM EDIT" },
      { b: 66, label: "2. Liability cap", old: "Rs. 10,00,000",      now: "none (uncapped)",   tag: "ROGUE COVENANT" },
      { b: 84, label: "3. Party",         old: "Dean &amp; Co. Ltd", now: "Dean Holdings Ltd", tag: "PARTY SWAP" },
    ];
    const RIDER = {
      u: 4, v: 100, w: 116, h: 38, tag: "UNAUTH. RIDER",
      lines: [
        "RIDER A. The Lessor may revise fees at any",
        "time without notice. The term renews",
        "automatically for successive 24-month",
        "periods unless cancelled 180 days prior.",
      ],
    };

    /* pen schedule: [travel start, travel seconds, draw seconds] per mark; each then lifts for 0.15 s */
    const schedule: [number, number, number, number?][] = [
      [3.1, 0.5, 0.6],
      [4.5, 0.5, 0.6],
      [5.9, 0.5, 0.6],
      [7.3, 0.6, 1.2],
    ];
    const HOME_AT = 9.4, HOME_DUR = 0.9, MARKS_OUT = 10.9, LAND0 = 0.8, LAND1 = 2.8, LIFT0 = 11.2, LIFT1 = 12.8;

    const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
    const smooth = (u: number) => u * u * (3 - 2 * u);
    const lerp = (a: number, b: number, u: number) => a + (b - a) * u;

    /* ── what is printed ──────────────────────────────────────────────────── */
    /* natural width of a monospace string: 0.6 em per visible character */
    const tw = (s: string, fs: number) => R(s.replace(/&amp;/g, "&").length * 0.6 * fs);
    const bar = (u: number, v: number, w: number, h = 2.2, f = "#d5d8de") =>
      `<rect x="${u}" y="${v}" width="${w}" height="${h}" rx="1.1" fill="${f}"/>`;
    const txt = (u: number, v: number, s: string, fs = 5.2, o = "") =>
      `<text x="${u}" y="${v}" font-size="${fs}" textLength="${tw(s, fs)}" lengthAdjust="spacingAndGlyphs" style="fill:#6c7b92" ${o}>${s}</text>`;
    const SAME =
      bar(10, 6, 100, 5, "#9aa1ab") +
      bar(10, 14, 150) +
      bar(10, 19.4, 128) +
      ROWS.map((r) => txt(10, r.b, r.label)).join("") +
      bar(10, 92, 176) +
      bar(10, 97.5, 150) +
      `<rect x="132" y="108" width="68" height="28" rx="2" fill="#eef3fb" stroke="#c3d4ee" stroke-width=".6"/>
       <path d="M138 126c4-13 6 3 10-5s5 8 8 1 4-6 7 1 6 3 9-3 5 4 9 1 4-5 8-2" fill="none" stroke="var(--navy)" stroke-width="1" stroke-linecap="round" stroke-linejoin="round"/>
       <rect x="138" y="130" width="52" height=".6" fill="#8fa9cf"/>`;
    const OLD = ROWS.map((r) => txt(76, r.b, r.old)).join("");

    /* ── markup ───────────────────────────────────────────────────────────── */
    const VW = 560, VH = 430, OX = 288, OY = 150;
    const uid = Math.random().toString(36).substring(2, 8);
    const u = (s: string) => `ar-${uid}-${s}`;

    const defs = `<defs>
      <radialGradient id="${u("lamp")}" cx=".5" cy=".5" r=".7">
        <stop offset="0" stop-color="#fff"/>
        <stop offset="1" stop-color="#d9e8fc"/>
      </radialGradient>
      <filter id="${u("blur")}" x="-20%" y="-30%" width="140%" height="170%">
        <feGaussianBlur stdDeviation="11"/>
      </filter>
      <filter id="${u("blur2")}" x="-20%" y="-30%" width="140%" height="170%">
        <feGaussianBlur stdDeviation="6"/>
      </filter>
    </defs>`;

    const shadow = `<g filter="url(#${u("blur")})" opacity=".26"><polygon fill="#1d4e8f" points="${pts(quad(-4, -2, TW + 12, TD + 8, -2))}"/></g>`;

    /* the light table: a body, a glowing panel, status lights and a knob on its front face */
    const dots = [26, 36, 46].map((x) => {
      const a = iso(x, TD, 7);
      return `<circle cx="${R(a[0])}" cy="${R(a[1])}" r="1.5" fill="var(--accent)"/>`;
    }).join("");
    const knob = (() => {
      const a = iso(TW - 34, TD, 7);
      return `<circle cx="${R(a[0])}" cy="${R(a[1])}" r="3.4" fill="#fff" stroke="#8fb0e0" stroke-width=".7"/><path d="M${R(a[0])} ${R(a[1] - 2.4)}V${R(a[1])}" stroke="#8fb0e0" stroke-width=".9" stroke-linecap="round"/>`;
    })();
    const table =
      box(0, 0, 0, TW, TD, ZT, "tbl") +
      poly(quad(7, 7, TW - 14, TD - 14, ZT + 0.1), "panel", `style="fill:url(#${u("lamp")})"`) +
      `<polygon data-lamp class="lampglow" points="${pts(quad(7, 7, TW - 14, TD - 14, ZT + 0.2))}"/>` +
      dots +
      knob;

    /* the original contract */
    const paper =
      box(SHX, SHY, ZT + 0.2, SW, SH, ZP - ZT - 0.2, "paper") +
      `<g transform="${flat(SHX, SHY, ZP + 0.05)}"><g data-same>${SAME}</g>${OLD}</g>`;

    /* the amended glass sheet: its own text, and the marks (which travel with it) */
    const insMarkup = ROWS.map(
      (r, k) =>
        `<text data-ins="${k}" x="76" y="${r.b - 6.4}" font-size="4.6" font-weight="700" textLength="${tw(r.now, 4.6)}" lengthAdjust="spacingAndGlyphs" style="fill:var(--flag)" opacity="0">${r.now}</text>`
    ).join("");
    const strikesMarkup = [
      ...ROWS.map((r) => `M74 ${r.b - 1.7}H${78 + tw(r.old, 5.2)}`),
      `M${RIDER.u} ${RIDER.v}H${RIDER.u + RIDER.w}V${RIDER.v + RIDER.h}H${RIDER.u}Z`,
    ]
      .map(
        (d, k) =>
          `<path data-mark="${k}" d="${d}" fill="none" stroke="var(--flag)" stroke-width="${k < 3 ? 1.5 : 1.3}" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" opacity="0"/>`
      )
      .join("");
    const tag = (x: number, y: number, s: string) => {
      const w = s.length * 3.45 + 8;
      return `<rect x="${x}" y="${y}" width="${R(w)}" height="7.4" rx="1.6" fill="var(--flag)"/><text class="tg" x="${x + 4}" y="${R(y + 5.2)}" font-size="4.6" font-weight="700">${s}</text>`;
    };
    const boxesMarkup =
      ROWS.map(
        (r, k) =>
          `<g data-box="${k}" opacity="0"><rect x="68" y="${r.b - 14}" width="76" height="17" rx="2" fill="var(--flag)" fill-opacity=".09" stroke="var(--flag)" stroke-width=".8"/>${tag(146, r.b - 9.5, r.tag)}</g>`
      ).join("") +
      `<g data-box="3" opacity="0"><rect x="${RIDER.u}" y="${RIDER.v}" width="${RIDER.w}" height="${RIDER.h}" rx="2" fill="var(--flag)" fill-opacity=".09"/>${tag(RIDER.u + RIDER.w + 3, RIDER.v, RIDER.tag)}</g>`;
    const riderMarkup = RIDER.lines.map((s, i) => txt(9, 108 + i * 7.6, s, 4.4)).join("");
    const sheet = `<g data-sheet>${box(SHX, SHY, ZG, SW, SH, GT, "gl")}
      <g transform="${flat(SHX, SHY, ZG + GT + 0.1)}">${riderMarkup}${insMarkup}${boxesMarkup}${strikesMarkup}</g></g>`;
    const sheetShadow = `<g data-sshadow filter="url(#${u("blur2")})"><polygon fill="#1d4e8f" points="${pts(quad(SHX + 4, SHY + 4, SW - 4, SH - 4, ZP + 0.1))}"/></g>`;

    /* the gantry: rails with screws, two posts, a beam, a carriage, a pen. Built around x = 0 and moved. */
    const rails = (y: number) => box(-90, y, 0, 340, 12, 10, "rail");
    let screws = "";
    for (let x = -70; x <= 230; x += 40) {
      const a = iso(x, 198, 10.1);
      screws += `<circle cx="${R(a[0])}" cy="${R(a[1])}" r="1" class="screw"/>`;
    }
    const pen = `<g data-pen>${box(-1.8, -1.8, 21, 3.6, 3.6, 30, "pen")}${box(-1.2, -1.2, ZG + GT + 0.1, 2.4, 2.4, 2.6, "nib")}</g>`;
    const gantry = `<g data-gantry>${box(-7, -26, 10, 14, 12, 44, "post")}${box(-5, -26, 54, 10, 230, 8, "beam")}
      <g data-car>${pen}${box(-9, -9, 46, 18, 18, 16, "car")}</g>${box(-7, 192, 10, 14, 12, 44, "post")}</g>`;

    target.innerHTML = `
      <style>
        .ar-${uid} {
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
        .ar-${uid} text { fill: var(--ink); }
        .ar-${uid} .tg { fill: #fff; }
        .ar-${uid} polygon { stroke-linejoin: round; }
        .ar-${uid} .tbl, .ar-${uid} .rail, .ar-${uid} .post, .ar-${uid} .beam, .ar-${uid} .car, .ar-${uid} .pen { stroke: #8ea9d3; stroke-width: .7; }
        .ar-${uid} .tbl.t { fill: #f2f6fd; }
        .ar-${uid} .tbl.r { fill: #c6d6ee; }
        .ar-${uid} .tbl.l { fill: #dbe6f6; }
        .ar-${uid} .panel { stroke: #b9cdea; stroke-width: .6; }
        .ar-${uid} .lampglow { fill: #fff; fill-opacity: .1; stroke: none; }
        .ar-${uid} .rail.t { fill: #f1f5fc; }
        .ar-${uid} .rail.r { fill: #c7d6ee; }
        .ar-${uid} .rail.l { fill: #dbe5f5; }
        .ar-${uid} .screw { fill: #8fa6cf; }
        .ar-${uid} .post.t, .ar-${uid} .beam.t { fill: #fff; }
        .ar-${uid} .post.r, .ar-${uid} .beam.r { fill: #c9d8ef; }
        .ar-${uid} .post.l, .ar-${uid} .beam.l { fill: #e0e8f6; }
        .ar-${uid} .car.t { fill: #fff; }
        .ar-${uid} .car.r { fill: #b9cdec; }
        .ar-${uid} .car.l { fill: #d6e2f6; }
        .ar-${uid} .pen.t { fill: #fff; }
        .ar-${uid} .pen.r { fill: #aebfdb; }
        .ar-${uid} .pen.l { fill: #cdd9ee; }
        .ar-${uid} .nib { stroke: #b3262b; stroke-width: .6; }
        .ar-${uid} .nib.t { fill: #ef6a6e; }
        .ar-${uid} .nib.r { fill: #d33a40; }
        .ar-${uid} .nib.l { fill: #e5484d; }
        .ar-${uid} .paper { stroke: #aebbd0; stroke-width: .6; }
        .ar-${uid} .paper.t { fill: #f7f7f4; }
        .ar-${uid} .paper.r { fill: #e1e5ec; }
        .ar-${uid} .paper.l { fill: #d0d7e3; }
        .ar-${uid} .gl { stroke: #8fb0e0; stroke-width: .9; }
        .ar-${uid} .gl.t { fill: #fff; fill-opacity: .4; }
        .ar-${uid} .gl.r { fill: #e4eefd; fill-opacity: .55; }
        .ar-${uid} .gl.l { fill: #cadcf8; fill-opacity: .45; }
      </style>
      <svg class="ar-${uid}" viewBox="0 0 ${VW} ${VH}" role="img" aria-label="An amended contract is laid over the original on a light table. A red pen strikes out each changed term and boxes the rider that was added.">
        ${defs}
        <g transform="translate(${OX} ${OY})">
          ${shadow}${rails(-26)}${table}${paper}${sheetShadow}${sheet}${rails(192)}${screws}${gantry}
        </g>
      </svg>
    `;

    const svg = target.querySelector("svg")!;
    if (!svg) return;

    const $ = (s: string) => svg.querySelector(s) as SVGElement | null;
    const $$ = (s: string) => [...svg.querySelectorAll(s)] as SVGElement[];

    const sheetEl = $('[data-sheet]');
    const sshadowEl = $('[data-sshadow]');
    const sameEl = $('[data-same]');
    const lampEl = $('[data-lamp]');
    const gantryEl = $('[data-gantry]');
    const carEl = $('[data-car]');
    const penEl = $('[data-pen]');
    const marksEls = $$('[data-mark]') as unknown as SVGPathElement[];
    const boxesEls = $$('[data-box]');
    const insEls = $$('[data-ins]');

    const set = (el: SVGElement | null, k: string, v: number | string) => {
      if (el) el.setAttribute(k, typeof v === "number" ? String(R(v)) : v);
    };

    /* the pen's route: park -> (travel, lower, draw along the mark, lift) x 4 -> park */
    const lens = marksEls.map((m) => {
      try {
        return m.getTotalLength() || 1;
      } catch {
        return 1;
      }
    });

    interface Segment {
      t0: number;
      t1: number;
      kind: "move" | "draw";
      from?: { x: number; y: number };
      to?: { x: number; y: number };
      z0?: number;
      z1?: number;
      k?: number;
    }

    const segs: Segment[] = [];
    let cur = { x: HOME.x, y: HOME.y };

    marksEls.forEach((m, k) => {
      const [a, tr, dr] = schedule[k];
      let p0 = { x: 0, y: 0 };
      let p1 = { x: 0, y: 0 };
      try {
        p0 = m.getPointAtLength(0);
        p1 = m.getPointAtLength(lens[k]);
      } catch {
        // fallback
      }
      const s = { x: SHX + p0.x, y: SHY + p0.y };
      const e = { x: SHX + p1.x, y: SHY + p1.y };

      segs.push({ t0: a, t1: a + tr, kind: "move", from: cur, to: s, z0: 1, z1: 1 });
      segs.push({ t0: a + tr, t1: a + tr + 0.15, kind: "move", from: s, to: s, z0: 1, z1: 0 });
      segs.push({ t0: a + tr + 0.15, t1: a + tr + 0.15 + dr, kind: "draw", k });
      segs.push({ t0: a + tr + 0.15 + dr, t1: a + tr + 0.3 + dr, kind: "move", from: e, to: e, z0: 0, z1: 1 });

      cur = e;
      schedule[k][3] = a + tr + 0.15 + dr; // when the stroke is finished
    });
    segs.push({ t0: HOME_AT, t1: HOME_AT + HOME_DUR, kind: "move", from: cur, to: HOME, z0: 1, z1: 1 });

    function penState(t: number) {
      let st = { x: HOME.x, y: HOME.y, z: 1 };
      for (const s of segs) {
        if (t < s.t0) break;
        if (s.kind === "draw" && s.k !== undefined) {
          const uNorm = smooth(clamp((t - s.t0) / (s.t1 - s.t0)));
          let p = { x: 0, y: 0 };
          try {
            p = marksEls[s.k].getPointAtLength(uNorm * lens[s.k]);
          } catch {
            // fallback
          }
          st = { x: SHX + p.x, y: SHY + p.y, z: 0 };
        } else if (s.from && s.to && s.z0 !== undefined && s.z1 !== undefined) {
          const uNorm = smooth(clamp((t - s.t0) / (s.t1 - s.t0)));
          st = {
            x: lerp(s.from.x, s.to.x, uNorm),
            y: lerp(s.from.y, s.to.y, uNorm),
            z: lerp(s.z0, s.z1, uNorm),
          };
        }
      }
      return st;
    }

    function frame(t: number) {
      /* the amended sheet lowers onto the original, and later lifts off again */
      const land = smooth(clamp((t - LAND0) / (LAND1 - LAND0))) * (1 - smooth(clamp((t - LIFT0) / (LIFT1 - LIFT0))));
      set(sheetEl, "transform", mv(0, 0, LIFT * (1 - land)));
      set(sshadowEl, "opacity", 0.2 * (1 - land));
      set(sameEl, "opacity", 1 - 0.5 * land); // what matches goes quiet
      set(lampEl, "fill-opacity", 0.1 + 0.07 * Math.sin((2 * Math.PI * 2 * t) / TOTAL));

      /* the pen */
      const p = penState(t);
      set(gantryEl, "transform", mv(p.x, 0, 0));
      set(carEl, "transform", mv(0, p.y, 0));
      set(penEl, "transform", mv(0, 0, PEN_UP * p.z));

      /* marks: the stroke follows the pen; the box, tag and new text fade in once it is done */
      const out = 1 - smooth(clamp((t - MARKS_OUT) / 0.7));
      marksEls.forEach((m, k) => {
        const [a, tr, dr, end = 0] = schedule[k];
        const dstart = a + tr + 0.15;
        const uNorm = smooth(clamp((t - dstart) / dr));
        set(m, "stroke-dashoffset", 1 - uNorm);
        set(m, "opacity", (t >= dstart ? 1 : 0) * out);
        const f = smooth(clamp((t - end) / 0.3)) * out;
        set(boxesEls[k], "opacity", f);
        if (insEls[k]) set(insEls[k], "opacity", f);
      });
    }

    /* loop: runs only while visible; honours prefers-reduced-motion */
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
    frame(still ? 10.2 : 0);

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
