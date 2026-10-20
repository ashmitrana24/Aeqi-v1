"use client";

import React, { useEffect, useRef } from "react";

interface RiskIsometricScanProps {
  onComplete?: () => void;
}

export const RISK_ANIMATION_SPEED = 1.75;
export const RISK_ANIMATION_DURATION = Number((18.8 / RISK_ANIMATION_SPEED).toFixed(2));

export function RiskIsometricScan({ onComplete }: RiskIsometricScanProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const onCompleteRef = useRef(onComplete);

  useEffect(() => {
    onCompleteRef.current = onComplete;
  }, [onComplete]);

  useEffect(() => {
    const target = containerRef.current;
    if (!target) return;

    const uid = Math.random().toString(36).substring(2, 8);
    const u = (s: string) => `rk-${uid}-${s}`;

    /* ── isometric camera: x runs right-down, y runs left-down, z is up. The camera looks along (1,1,1). ── */
    const C = Math.cos(Math.PI / 6),
      CF = C.toFixed(4);
    const iso = (x: number, y: number, z = 0): [number, number] => [
      (x - y) * C,
      (x + y) * 0.5 - z,
    ];
    const R = (v: number) => Math.round(v * 100) / 100;
    const P2 = (p: [number, number]) => `${R(p[0])},${R(p[1])}`;
    const pts = (a: [number, number][]) => a.map(P2).join(" ");
    const quad = (
      x: number,
      y: number,
      w: number,
      d: number,
      z: number
    ): [number, number][] => [
      iso(x, y, z),
      iso(x + w, y, z),
      iso(x + w, y + d, z),
      iso(x, y + d, z),
    ];
    const poly = (a: [number, number][], cls: string, extra = "") =>
      `<polygon class="${cls}" ${extra} points="${pts(a)}"/>`;
    /* lays 2D content (x right, y down) on the horizontal plane z; local (0,0) maps to world (x,y) */
    const flat = (x: number, y: number, z: number) => {
      const [e, f] = iso(x, y, z);
      return `matrix(${CF} .5 -${CF} .5 ${R(e)} ${R(f)})`;
    };
    /* lays 2D content on the vertical plane that faces the viewer along y: local u runs along x, v runs down from z */
    const wall = (x: number, y: number, z: number) => {
      const [e, f] = iso(x, y, z);
      return `matrix(${CF} .5 0 1 ${R(e)} ${R(f)})`;
    };
    const box = (
      x: number,
      y: number,
      z: number,
      w: number,
      d: number,
      h: number,
      k: string,
      tf = ""
    ) => {
      const t = z + h;
      return (
        poly(
          [
            iso(x + w, y, z),
            iso(x + w, y + d, z),
            iso(x + w, y + d, t),
            iso(x + w, y, t),
          ],
          k + " r"
        ) +
        poly(
          [
            iso(x, y + d, z),
            iso(x + w, y + d, z),
            iso(x + w, y + d, t),
            iso(x, y + d, t),
          ],
          k + " l"
        ) +
        poly(quad(x, y, w, d, t), k + " t", tf)
      );
    };
    const mv = (dx: number, dy: number, dz: number) => {
      const p = iso(dx, dy, dz);
      return `translate(${R(p[0])} ${R(p[1])})`;
    };

    /* ── world ────────────────────────────────────────────────────────────── */
    const BW = 230,
      BZ = 12; // scale base: width (x), height
    const BY = 30,
      BD = 140; // scale base: y start, depth
    const PX = 14,
      PY = 42,
      PW = 202,
      PD = 116,
      PZ = 20,
      PT = 6; // the pan (platform) on its springs
    const ZTOP = PZ + PT; // pan top at rest
    const SLAB = { y: 8, d: 12, h: 150 }; // the gauge column behind the scale
    const SX = 24,
      SY = 52,
      SWD = 110,
      SDP = 98; // the contract on the pan
    const WX = 172,
      WY = 52,
      WS = 30; // where the weights stack on the pan
    const FALL = 36; // how far above its place a weight appears
    const SINK = 9; // pan travel at probability 1
    const CY = 9.4,
      TOTAL = 18.8; // one contract per half; seconds in model timeline

    const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
    const smooth = (u: number) => u * u * (3 - 2 * u);

    /* the two contracts. `m` is where the signal sits on the page (u, v, w, h); `drops` are when each weight is released. */
    const CON = [
      {
        id: "a",
        verdict: "LOW RISK",
        hi: false,
        vAt: 4.5,
        drops: [1.9, 3.3],
        sig: [
          { n: "FONT DRIFT", p: 4, m: [6, 17, 96, 8] },
          { n: "DATE FORMAT", p: 3, m: [66, 3.5, 40, 10] },
        ],
      },
      {
        id: "b",
        verdict: "HIGH RISK",
        hi: true,
        vAt: 5.5,
        drops: [1.3, 2.1, 2.9, 3.7, 4.5],
        sig: [
          { n: "DATE ALTERED", p: 14, m: [66, 3.5, 40, 10] },
          { n: "SIGNATURE FORGED", p: 28, m: [5, 72, 50, 22] },
          { n: "AMOUNT MISMATCH", p: 22, m: [5, 34, 88, 10] },
          { n: "STAMP INVALID", p: 10, m: [70, 70, 34, 26] },
          { n: "TEXT EDITED", p: 4, m: [5, 60, 80, 8] },
        ],
      },
    ];
    const wH = (p: number) => R(4.5 + p * 0.36); // block height grows with the signal's weight
    const FALL_T = 0.55,
      IN_T = 0.9,
      OUT_AT = 7.9,
      WOUT = 7.4;

    /* ── what is printed on the contracts ─────────────────────────────────── */
    const tw = (s: string, fs: number) => R(s.length * 0.6 * fs);
    const bar = (u: number, v: number, w: number, h = 2.2, f = "#d5d8de") =>
      `<rect x="${u}" y="${v}" width="${w}" height="${h}" rx="1.1" fill="${f}"/>`;
    const txt = (u: number, v: number, s: string, fs = 4.2, o = "") =>
      `<text x="${u}" y="${v}" font-size="${fs}" textLength="${tw(
        s,
        fs
      )}" lengthAdjust="spacingAndGlyphs" style="fill:#6c7b92" ${o}>${s}</text>`;
    const sign = (d: string) =>
      `<path d="${d}" fill="none" stroke="var(--navy)" stroke-width="1" stroke-linecap="round" stroke-linejoin="round"/>`;
    const stamp = `<circle cx="87" cy="83" r="11" fill="none" stroke="#8fa9cf" stroke-width=".8"/><circle cx="87" cy="83" r="7.4" fill="none" stroke="#b7c8e3" stroke-width=".6"/>
      <rect x="80" y="82" width="14" height="1.6" rx=".8" fill="#9db4d8"/>`;
    const PAGE = [
      bar(8, 7, 50, 4.2, "#9aa1ab") +
        txt(70, 10.4, "12 MAR 2026", 3.6) +
        bar(8, 20, 94) +
        bar(8, 25.5, 78) +
        bar(8, 31, 90) +
        txt(9, 42, "TOTAL  Rs. 8,50,000", 4.2) +
        bar(8, 50, 94) +
        bar(8, 55.5, 70) +
        bar(8, 65, 66, 2.6, "#c2c7cf") +
        sign("M9 89c4-12 6 3 10-5s5 8 8 1 4-6 7 1 6 3 9-3 5 4 9 1") +
        `<rect x="9" y="92.4" width="42" height=".6" fill="#8fa9cf"/>` +
        stamp,
      bar(8, 7, 36, 4.2, "#9aa1ab") +
        bar(8, 12.4, 22, 2) +
        txt(70, 10.4, "12 MAR 2026", 3.6) +
        bar(8, 20, 90) +
        bar(8, 25.5, 94) +
        bar(8, 31, 70) +
        txt(9, 42, "TOTAL  Rs. 8,50,000", 4.2) +
        bar(8, 50, 90) +
        bar(8, 55.5, 94) +
        bar(8, 65, 56, 2.6, "#c2c7cf") +
        sign("M9 88c5-10 5 4 9-4s6 9 9 0 4-5 7 2 6 2 9-4 5 5 8 1") +
        `<rect x="9" y="92.4" width="42" height=".6" fill="#8fa9cf"/>` +
        stamp,
    ];

    /* ── markup ───────────────────────────────────────────────────────────── */
    const VW = 430,
      VH = 380,
      OX = 192,
      OY = 165;
    const GX = 8,
      GY = 8,
      GW = 214,
      GH = 100; // screen on the gauge column
    const DCX = 68,
      DCY = 80,
      DR = 42; // dial centre and radius (screen units)

    const defs = `<defs>
      <filter id="${u(
        "blur"
      )}" x="-20%" y="-30%" width="140%" height="170%"><feGaussianBlur stdDeviation="11"/></filter>
    </defs>`;

    const shadow = `<g filter="url(#${u(
      "blur"
    )})" opacity=".26"><polygon fill="#1d4e8f" points="${pts(
      quad(-4, 2, BW + 12, BY + BD + 6, -2)
    )}"/></g>`;

    /* gauge column: housing, a screen with a half-dial, a signal list and a verdict */
    const arc = (r: number, s0: number, s1: number) => {
      const a = (s: number) => Math.PI * (1 - s),
        p = (s: number) => [DCX + r * Math.cos(a(s)), DCY - r * Math.sin(a(s))];
      const [x0, y0] = p(s0),
        [x1, y1] = p(s1);
      return `M${R(x0)} ${R(y0)}A${r} ${r} 0 0 1 ${R(x1)} ${R(y1)}`;
    };
    let ticks = "";
    for (let i = 0; i <= 10; i++) {
      const a = Math.PI * (1 - i / 10),
        c = Math.cos(a),
        s = Math.sin(a),
        r0 = DR - 7,
        r1 = DR - (i % 5 ? 10 : 13);
      ticks += `<path d="M${R(DCX + r0 * c)} ${R(DCY - r0 * s)}L${R(
        DCX + r1 * c
      )} ${R(DCY - r1 * s)}" stroke="#8fa6cf" stroke-width="${
        i % 5 ? 0.6 : 0.9
      }"/>`;
    }
    const dial = `<g stroke-linecap="butt" fill="none">
        <path d="${arc(DR, 0, 1)}" stroke="#e6eefa" stroke-width="9"/>
        <path d="${arc(DR, 0, 0.35)}" stroke="var(--accent)" stroke-width="6"/>
        <path d="${arc(DR, 0.35, 0.6)}" stroke="#aec6ea" stroke-width="6"/>
        <path d="${arc(DR, 0.6, 1)}" stroke="var(--flag)" stroke-width="6"/></g>${ticks}
      <text x="${DCX - DR}" y="${
      DCY + 8
    }" font-size="4.4" text-anchor="middle" style="fill:#8fa6cf">0</text>
      <text x="${DCX + DR}" y="${
      DCY + 8
    }" font-size="4.4" text-anchor="middle" style="fill:#8fa6cf">1.0</text>
      <g data-needle><path d="M-1.6 0L0 ${-(
        DR - 4
      )}L1.6 0Z" fill="var(--navy)"/><circle r="3.6" fill="#fff" stroke="var(--navy)" stroke-width="1.2"/></g>
      <text data-num x="${DCX}" y="${
      DCY + 21
    }" font-size="14" font-weight="700" text-anchor="middle">0.00</text>
      <text x="${DCX}" y="${
      GY + 10.5
    }" font-size="4.6" font-weight="700" text-anchor="middle" style="fill:#8fa6cf" letter-spacing=".4">FRAUD PROBABILITY</text>`;

    const lists = CON.map((c, k) => {
      const rows = c.sig
        .map((s, i) => {
          const y = 22 + i * 11.4,
            red = c.hi;
          return `<g data-row="${k}-${i}" opacity="0"><rect x="128" y="${y}" width="86" height="9.4" rx="2" fill="${
            red ? "#fdeeee" : "#eef3fb"
          }"/>
          <rect x="128" y="${y}" width="2.4" height="9.4" rx="1.2" fill="${
            red ? "var(--flag)" : "var(--accent)"
          }"/>
          <text x="133" y="${y + 6.9}" font-size="4.8" style="fill:var(--ink)">${
            s.n
          }</text>
          <text x="210" y="${
            y + 6.8
          }" font-size="5.2" font-weight="700" text-anchor="end" style="fill:${
            red ? "var(--flag)" : "var(--accent)"
          }">+${s.p}</text></g>`;
        })
        .join("");
      const pill = `<g data-verdict="${k}" opacity="0"><rect x="128" y="85" width="86" height="12" rx="2.4" style="fill:${
        c.hi ? "var(--flag)" : "var(--accent)"
      }"/>
        <text class="tg" x="171" y="93.4" font-size="5.6" font-weight="700" text-anchor="middle" letter-spacing=".5">${
          c.verdict
        }</text></g>`;
      return rows + pill;
    }).join("");

    const vents = [122, 128, 134]
      .map(
        (v) =>
          `<rect x="16" y="${v}" width="70" height="2" rx="1" fill="#c6d6ee"/>`
      )
      .join("");
    const lampsMarkup = `<circle cx="204" cy="130" r="5" fill="#dbe6f6" stroke="#b9cdea" stroke-width=".7"/>
      <circle data-lamp="0" cx="204" cy="130" r="3.2" style="fill:var(--accent)" opacity="0"/><circle data-lamp="1" cx="204" cy="130" r="3.2" style="fill:var(--flag)" opacity="0"/>`;
    const slab =
      box(0, SLAB.y, 0, BW, SLAB.d, SLAB.h, "slab") +
      `<g transform="${wall(0, SLAB.y + SLAB.d, SLAB.h)}">
        <rect x="${GX}" y="${GY}" width="${GW}" height="${GH}" rx="4" fill="#fff" stroke="#b9cdea" stroke-width=".9"/>
        <g transform="translate(${GX} ${GY})"><g transform="translate(${ -GX} ${ -GY})">${dial}
        <text x="128" y="${
          GY + 10.5
        }" font-size="4.6" font-weight="700" style="fill:#8fa6cf" letter-spacing=".4">SIGNALS FOUND</text>${lists}</g></g>
        <text x="16" y="117" font-size="4.4" style="fill:#8fa6cf" letter-spacing=".6">RISK ENGINE</text>${vents}${lampsMarkup}</g>`;

    /* the scale: base with ruler ticks and lights, three springs, a pan that rides on them */
    let tickMarks = "";
    for (let x = 60; x <= 200; x += 10) {
      const a = iso(x, BY + BD, 3),
        b = iso(x, BY + BD, x % 50 ? 5 : 7);
      tickMarks += `<path d="M${R(a[0])} ${R(a[1])}L${R(b[0])} ${R(
        b[1]
      )}" stroke="#8ea9d3" stroke-width=".7"/>`;
    }
    const dots = [18, 28, 38]
      .map((x) => {
        const a = iso(x, BY + BD, 6);
        return `<circle cx="${R(a[0])}" cy="${R(
          a[1]
        )}" r="1.5" fill="var(--accent)"/>`;
      })
      .join("");
    const base = box(0, BY, 0, BW, BD, BZ, "tbl") + dots + tickMarks;

    const spring = (x: number, y: number) => {
      let s = box(x, y, BZ, 8, 8, 12, "spr");
      for (let z = BZ + 2; z < 24; z += 2.4) {
        const a = iso(x, y + 8, z),
          b = iso(x + 8, y + 8, z),
          c = iso(x + 8, y, z);
        s += `<path d="M${P2(a)}L${P2(b)}L${P2(
          c
        )}" fill="none" stroke="#8ea9d3" stroke-width=".7"/>`;
      }
      return s;
    };
    const springs = spring(206, 48) + spring(20, 148) + spring(206, 148);

    /* everything on the pan moves with it */
    const pan =
      box(PX, PY, PZ, PW, PD, PT, "pan") +
      poly(quad(PX + 6, PY + 6, PW - 12, PD - 12, ZTOP + 0.05), "panin");

    const sheets = CON.map((c, k) => {
      const marks = c.sig
        .map(
          (s, i) => `<rect data-mark="${k}-${i}" x="${s.m[0]}" y="${
            s.m[1]
          }" width="${s.m[2]}" height="${s.m[3]}" rx="2" opacity="0"
        style="fill:${c.hi ? "var(--flag)" : "var(--accent)"};stroke:${
            c.hi ? "var(--flag)" : "var(--accent)"
          }" fill-opacity=".1" stroke-width="1"/>`
        )
        .join("");
      return `<g data-sheet="${k}" opacity="0">${box(
        SX,
        SY,
        ZTOP + 0.1,
        SWD,
        SDP,
        1.4,
        "paper"
      )}
        <g transform="${flat(SX, SY, ZTOP + 1.55)}">${PAGE[k]}${marks}</g></g>`;
    }).join("");

    /* the weights: one block per signal, stacked on the right of the pan; the label sits on the front face */
    const weights = CON.map((c, k) => {
      let z = ZTOP;
      return c.sig
        .map((s, i) => {
          const h = wH(s.p),
            cls = c.hi ? "wr" : "wb",
            top = z + h;
          const g = `<g data-w="${k}-${i}" opacity="0">${box(
            WX,
            WY,
            z,
            WS,
            WS,
            h,
            cls
          )}
          <g transform="${wall(WX, WY + WS, top)}"><text class="wl" x="${
            WS / 2
          }" y="${R(h / 2 + 2.2)}" font-size="${
            h > 10 ? 6.4 : 4.8
          }" font-weight="700" text-anchor="middle">+${s.p}</text></g></g>`;
          z = top;
          return g;
        })
        .join("");
    }).join("");

    target.innerHTML = `
      <style>
        .rk-${uid} {
          display: block;
          width: 100%;
          height: auto;
          max-height: 100%;
          --accent: #4a8fdc;
          --navy: #1f4a8a;
          --ink: #1b4373;
          --flag: #e5484d;
          font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
        }
        .rk-${uid} text { fill: var(--ink); }
        .rk-${uid} .tg, .rk-${uid} .wl { fill: #fff; }
        .rk-${uid} polygon { stroke-linejoin: round; }
        .rk-${uid} .tbl, .rk-${uid} .slab, .rk-${uid} .spr, .rk-${uid} .pan { stroke: #8ea9d3; stroke-width: .7; }
        .rk-${uid} .tbl.t { fill: #f2f6fd; }
        .rk-${uid} .tbl.r { fill: #c6d6ee; }
        .rk-${uid} .tbl.l { fill: #dbe6f6; }
        .rk-${uid} .slab.t { fill: #f4f8fe; }
        .rk-${uid} .slab.r { fill: #c6d6ee; }
        .rk-${uid} .slab.l { fill: #e9f0fb; }
        .rk-${uid} .spr.t { fill: #e1eaf8; }
        .rk-${uid} .spr.r { fill: #b4c8e8; }
        .rk-${uid} .spr.l { fill: #cbdaf2; }
        .rk-${uid} .pan.t { fill: #fff; }
        .rk-${uid} .pan.r { fill: #c9d8ef; }
        .rk-${uid} .pan.l { fill: #e0e8f6; }
        .rk-${uid} .panin { fill: #eaf1fc; stroke: #c3d4ee; stroke-width: .6; }
        .rk-${uid} .paper { stroke: #aebbd0; stroke-width: .6; }
        .rk-${uid} .paper.t { fill: #f7f7f4; }
        .rk-${uid} .paper.r { fill: #e1e5ec; }
        .rk-${uid} .paper.l { fill: #d0d7e3; }
        .rk-${uid} .wr { stroke: #b3262b; stroke-width: .7; }
        .rk-${uid} .wr.t { fill: #ef6a6e; }
        .rk-${uid} .wr.r { fill: #cf3a40; }
        .rk-${uid} .wr.l { fill: #e5484d; }
        .rk-${uid} .wb { stroke: #5f86c4; stroke-width: .7; }
        .rk-${uid} .wb.t { fill: #e3eeff; }
        .rk-${uid} .wb.r { fill: #6f97d6; }
        .rk-${uid} .wb.l { fill: #8fb2e8; }
      </style>
      <svg class="rk-${uid}" viewBox="0 0 ${VW} ${VH}" role="img" aria-label="A contract sits on a scale. Each fraud signal found drops a weight onto it and the gauge needle climbs to the fraud probability: a clean contract scores low, a tampered one scores high.">
        ${defs}
        <g transform="translate(${OX} ${OY})">
          ${shadow}${slab}${base}${springs}
          <g data-pan>${pan}${sheets}${weights}</g>
        </g>
      </svg>
    `;

    const svg = target.querySelector("svg")!;
    if (!svg) return;
    const $ = (s: string) => svg.querySelector(s);
    const set = (el: Element | null, k: string, v: number | string) =>
      el && el.setAttribute(k, typeof v === "number" ? String(R(v)) : v);

    const panEl = $("[data-pan]");
    const needle = $("[data-needle]");
    const num = $("[data-num]");
    const sheetsEls = CON.map((_, k) => $(`[data-sheet="${k}"]`));
    const lamps = [$('[data-lamp="0"]'), $('[data-lamp="1"]')];
    const verd = CON.map((_, k) => $(`[data-verdict="${k}"]`));
    const el = CON.map((c, k) =>
      c.sig.map((_, i) => ({
        w: $(`[data-w="${k}-${i}"]`),
        m: $(`[data-mark="${k}-${i}"]`),
        r: $(`[data-row="${k}-${i}"]`),
      }))
    );
    let lastNum = "";

    function frame(t: number) {
      let score = 0,
        wobble = 0;
      CON.forEach((c, k) => {
        const lt = t - k * CY,
          n = c.sig.length;

        /* the contract drops onto the pan, and later slides off */
        const a = smooth(clamp(lt / IN_T)),
          b = smooth(clamp((lt - OUT_AT) / 1.0));
        set(sheetsEls[k], "opacity", a * (1 - b));
        set(sheetsEls[k], "transform", mv(-46 * b, 0, 38 * (1 - a)));

        c.sig.forEach((s, i) => {
          const item = el[k][i],
            wl = lt - c.drops[i];
          /* weight: falls, lands, later lifts off (top block first) */
          const fu = clamp(wl / FALL_T),
            ex = clamp((lt - (WOUT + (n - 1 - i) * 0.12)) / 0.55),
            exs = smooth(ex);
          const dz = FALL * (1 - fu * fu) + 30 * exs;
          set(item.w, "transform", mv(0, 0, dz));
          set(item.w, "opacity", smooth(clamp(wl / 0.3)) * (1 - exs));
          /* its spot on the page lights up just before it is released, and fades as the weights leave */
          set(
            item.m,
            "opacity",
            smooth(clamp((wl + 0.15) / 0.3)) *
              (1 - smooth(clamp((lt - WOUT) / 0.5)))
          );
          /* its row on the gauge */
          const rf =
            smooth(clamp((wl - 0.4) / 0.3)) *
            (1 - smooth(clamp((lt - 7.35) / 0.4)));
          set(item.r, "opacity", rf);
          set(item.r, "transform", `translate(${R(8 * (1 - rf))} 0)`);
          /* score: counts when the block lands, leaves when it lifts, with a small overshoot on impact */
          score +=
            (s.p / 100) *
            smooth(clamp((wl - FALL_T + 0.05) / 0.15)) *
            (1 - exs);
          const dt = wl - FALL_T;
          if (dt > 0)
            wobble +=
              (s.p / 100) *
              0.22 *
              Math.exp(-5 * dt) *
              Math.sin(16 * dt) *
              (1 - exs);
        });

        const vf =
          smooth(clamp((lt - c.vAt) / 0.4)) *
          (1 - smooth(clamp((lt - 7.3) / 0.4)));
        set(verd[k], "opacity", vf);
        set(lamps[k], "opacity", vf);
      });

      const disp = score + wobble;
      set(panEl, "transform", mv(0, 0, -SINK * disp));
      set(
        needle,
        "transform",
        `translate(${DCX} ${DCY}) rotate(${R(
          -90 + 180 * clamp(disp, -0.02, 1.04)
        )})`
      );
      const s = score.toFixed(2);
      if (s !== lastNum) {
        if (num) num.textContent = s;
        lastNum = s;
      }
      set(num, "style", `fill:${score >= 0.6 ? "var(--flag)" : "var(--ink)"}`);
    }

    let raf = 0,
      t0 = 0,
      running = false,
      currentTime = 0,
      completedOnce = false;

    const tick = (now: number) => {
      if (!running) return;
      const realElapsed = (now - t0) / 1000;
      if (realElapsed >= RISK_ANIMATION_DURATION && !completedOnce) {
        completedOnce = true;
        onCompleteRef.current?.();
      }
      currentTime = (realElapsed * RISK_ANIMATION_SPEED) % TOTAL;
      frame(currentTime);
      raf = requestAnimationFrame(tick);
    };

    const run = () => {
      if (running) return;
      running = true;
      t0 = performance.now() - (currentTime / RISK_ANIMATION_SPEED) * 1000;
      raf = requestAnimationFrame(tick);
    };

    const stop = () => {
      running = false;
      cancelAnimationFrame(raf);
    };

    const still =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    frame(still ? CY + 6.6 : 0);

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
