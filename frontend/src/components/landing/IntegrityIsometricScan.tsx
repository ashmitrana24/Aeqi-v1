"use client";

import React, { useEffect, useRef } from "react";

export const INTEGRITY_ANIMATION_SPEED = 1.35;
export const INTEGRITY_ANIMATION_DURATION = Number((19.2 / INTEGRITY_ANIMATION_SPEED).toFixed(1));

interface IntegrityIsometricScanProps {
  speed?: number;
  onComplete?: () => void;
}

export function IntegrityIsometricScan({
  speed = INTEGRITY_ANIMATION_SPEED,
  onComplete,
}: IntegrityIsometricScanProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const onCompleteRef = useRef(onComplete);

  useEffect(() => {
    onCompleteRef.current = onComplete;
  }, [onComplete]);

  useEffect(() => {
    const target = containerRef.current;
    if (!target) return;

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
    const quad = (x: number, y: number, w: number, d: number, z: number): [number, number][] => [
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
          [iso(x + w, y, z), iso(x + w, y + d, z), iso(x + w, y + d, t), iso(x + w, y, t)],
          k + " r"
        ) +
        poly(
          [iso(x, y + d, z), iso(x + w, y + d, z), iso(x + w, y + d, t), iso(x, y + d, t)],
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
    const TW = 240,
      TD = 170,
      ZT = 12; // table: size and top height
    const SX = 20,
      SY = 40,
      SWD = 130,
      SDP = 100; // the contract and its footprint
    const ZS = ZT + 0.2,
      ST = 1.4,
      ZST = ZS + ST; // sheet bottom, thickness, top
    const PU = 3,
      PV = 62,
      PWD = 58,
      PDP = 34,
      PTH = 2.6; // the glass plate, in sheet coordinates
    const SEAL = { u: 96, v: 40, r: 15 }; // where the seal lands, in sheet coordinates
    const HC = { x: SX + SEAL.u, y: SY + SEAL.v }; // press centre in world coordinates
    const HEAD = 30,
      HEAD_H = 8,
      HEAD_Z = 50; // seal plate: size, height, resting bottom
    const TRAVEL = HEAD_Z - ZST - 0.2; // how far the press comes down
    const ARM_Z = 118; // arm bottom
    const PLATE_LIFT = 44,
      SHEET_DROP = 38;
    const CY = 9.6,
      TOTAL = 2 * CY; // one contract per half; 19.2 seconds total cycle

    const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
    const smooth = (u: number) => u * u * (3 - 2 * u);

    /* timeline within one contract's half (seconds) */
    const T = {
      in: 0.9,
      plate: 1.0,
      scan0: 2.1,
      scan1: 3.5,
      tag: 3.5,
      chip: 3.9,
      press0: 4.9,
      platOut: 6.4,
      tagOut: 7.3,
      out: 7.8,
    };

    /* ── what is printed on the contracts ─────────────────────────────────── */
    const tw = (s: string, fs: number) => R(s.length * 0.6 * fs);
    const bar = (u: number, v: number, w: number, h = 2.2, f = "#d5d8de") =>
      `<rect x="${u}" y="${v}" width="${w}" height="${h}" rx="1.1" fill="${f}"/>`;
    const txt = (u: number, v: number, s: string, fs = 4.2, o = "") =>
      `<text x="${u}" y="${v}" font-size="${fs}" textLength="${tw(
        s,
        fs
      )}" lengthAdjust="spacingAndGlyphs" style="fill:#6c7b92" ${o}>${s}</text>`;
    const SIG = [
      "M10 86c4-12 6 3 10-5s5 8 8 1 4-6 7 1 6 3 9-3 5 4 9 1",
      "M9 85c6 6 7-15 12-3s7 9 10-7 6 10 11 3 7-2 13 4",
    ];
    const PAGE = [
      bar(8, 8, 56, 4.4, "#9aa1ab") +
        bar(8, 15.5, 70) +
        bar(8, 21, 62) +
        bar(8, 26.5, 74) +
        bar(8, 32, 58) +
        txt(9, 41, "SERVICE AGREEMENT", 3.8),
      bar(8, 8, 44, 4.4, "#9aa1ab") +
        bar(8, 15.5, 62) +
        bar(8, 21, 74) +
        bar(8, 26.5, 66) +
        bar(8, 32, 72) +
        txt(9, 41, "SERVICE AGREEMENT", 3.8),
    ];
    const CON = [
      { ok: true, tag: "SIGNATURE MATCH", hash: "9F3A…C21B" },
      { ok: false, tag: "SIGNATURE FORGED", hash: "41D7…08EE" },
    ];

    /* ── markup ───────────────────────────────────────────────────────────── */
    const VW = 430,
      VH = 340,
      OX = 186,
      OY = 98;
    const uid = Math.random().toString(36).substring(2, 8);
    const u = (s: string) => `ig-${uid}-${s}`;

    const defs = `<defs>
      <radialGradient id="${u("lamp")}" cx=".5" cy=".5" r=".7">
        <stop offset="0" stop-color="#fff"/>
        <stop offset="1" stop-color="#d9e8fc"/>
      </radialGradient>
      <filter id="${u("blur")}" x="-20%" y="-30%" width="140%" height="170%">
        <feGaussianBlur stdDeviation="11"/>
      </filter>
      <filter id="${u("blur2")}" x="-30%" y="-30%" width="160%" height="170%">
        <feGaussianBlur stdDeviation="5"/>
      </filter>
    </defs>`;

    const shadow = `<g filter="url(#${u(
      "blur"
    )})" opacity=".26"><polygon fill="#1d4e8f" points="${pts(
      quad(-4, -2, TW + 12, TD + 8, -2)
    )}"/></g>`;

    /* the table: a body, a glowing panel, status lights and a knob on its front face */
    const dots = [26, 36, 46]
      .map((x) => {
        const a = iso(x, TD, 6.5);
        return `<circle cx="${R(a[0])}" cy="${R(a[1])}" r="1.5" fill="var(--accent)"/>`;
      })
      .join("");

    const knob = (() => {
      const a = iso(TW - 34, TD, 6.5);
      return `<circle cx="${R(a[0])}" cy="${R(
        a[1]
      )}" r="3.4" fill="#fff" stroke="#8fb0e0" stroke-width=".7"/><path d="M${R(a[0])} ${R(
        a[1] - 2.4
      )}V${R(a[1])}" stroke="#8fb0e0" stroke-width=".9" stroke-linecap="round"/>`;
    })();

    const table =
      box(0, 0, 0, TW, TD, ZT, "tbl") +
      poly(quad(7, 7, TW - 14, TD - 14, ZT + 0.1), "panel", `style="fill:url(#${u("lamp")})"`) +
      dots +
      knob;

    /* contracts: page, signature, fingerprint chip, verdict tag, seal or refusal mark. All travel with the sheet. */
    const tag = (x: number, y: number, s: string, fill: string) => {
      const w = s.length * 3.45 + 8;
      return `<rect x="${x}" y="${y}" width="${R(
        w
      )}" height="7.4" rx="1.6" style="fill:${fill}"/><text class="tg" x="${x + 4}" y="${R(
        y + 5.2
      )}" font-size="4.6" font-weight="700">${s}</text>`;
    };

    const sheets = CON.map((c, k) => {
      const col = c.ok ? "var(--ok)" : "var(--flag)";
      const bars = [0, 1, 2, 3, 4, 5, 6, 7]
        .map(
          (i) =>
            `<rect data-bar="${k}-${i}" x="${99 + i * 2.3}" y="${R(
              75.5 + ((i * 5) % 4) * 0.4
            )}" width="1.5" height="${R(6 - ((i * 3) % 4) * 1)}" opacity="0" style="fill:${col}"/>`
        )
        .join("");
      const glyph = c.ok
        ? `<path d="M118.2 79.2l2 2.2 4-4.8" fill="none" stroke="var(--ok)" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>`
        : `<path d="M118.4 76.4l5 5.2M123.4 76.4l-5 5.2" fill="none" stroke="var(--flag)" stroke-width="1.5" stroke-linecap="round"/>`;
      const chip = `<g data-chip="${k}" opacity="0"><rect x="66" y="70" width="62" height="16" rx="2" fill="${
        c.ok ? "#eef3fb" : "#fdeeee"
      }" stroke="${c.ok ? "#c3d4ee" : "#f1bcbe"}" stroke-width=".6"/>
        <text x="70" y="75.6" font-size="3.4" style="fill:#8fa6cf" letter-spacing=".3">SHA-256</text>
        <text x="70" y="82.6" font-size="4.4" font-weight="700" style="fill:${col}">${c.hash}</text>${bars}${glyph}</g>`;
      const seal = c.ok
        ? `<g data-seal="${k}" opacity="0"><g transform="translate(${SEAL.u} ${SEAL.v})"><g data-sealscale><circle r="${SEAL.r}" fill="var(--ok)" fill-opacity=".1" stroke="var(--ok)" stroke-width="1.6"/>
            <circle r="${SEAL.r - 3.6}" fill="none" stroke="var(--ok)" stroke-width=".6"/><path d="M-5.4 .4l3.8 4.2 7.4-8.6" fill="none" stroke="var(--ok)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g></g></g>`
        : `<g data-seal="${k}" opacity="0"><g transform="translate(${SEAL.u} ${SEAL.v})"><circle r="${SEAL.r}" fill="var(--flag)" fill-opacity=".08" stroke="var(--flag)" stroke-width="1.4" stroke-dasharray="3 2.4"/>
            <path d="M-5 -5l10 10M5 -5l-10 10" fill="none" stroke="var(--flag)" stroke-width="2" stroke-linecap="round"/></g></g>`;
      return `<g data-sheet="${k}" opacity="0">${box(SX, SY, ZS, SWD, SDP, ST, "paper")}
        <g transform="${flat(SX, SY, ZST + 0.05)}">${PAGE[k]}
          <path d="${SIG[k]}" fill="none" stroke="var(--navy)" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round"/>
          <rect x="9" y="91.4" width="46" height=".6" fill="#8fa9cf"/>
          <g data-tag="${k}" opacity="0">${tag(4, 51, c.tag, col)}</g>${chip}${seal}</g></g>`;
    }).join("");

    /* the glass plate with the signature on file; it carries its own scan line and match trace */
    const plates = CON.map((c, k) => {
      const col = c.ok ? "var(--ok)" : "var(--flag)";
      return `<g data-plate="${k}" opacity="0">${box(
        SX + PU,
        SY + PV,
        ZST + 0.1,
        PWD,
        PDP,
        PTH,
        "gl"
      )}
        <g transform="${flat(SX + PU, SY + PV, ZST + 0.1 + PTH + 0.05)}"><g transform="translate(${
        -PU
      } ${-PV})">
          <path d="${
            SIG[0]
          }" fill="none" stroke="var(--accent)" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round" opacity=".85"/>
          <path data-trace="${k}" d="${
        SIG[c.ok ? 0 : 1]
      }" fill="none" stroke="${col}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1"/>
          <rect data-scan="${k}" x="${PU}" y="${PV}" width="1.2" height="${PDP}" opacity="0" style="fill:var(--accent)"/>
          <text x="${PU + 2}" y="${
        PV + 5.6
      }" font-size="3.6" font-weight="700" style="fill:var(--accent)" letter-spacing=".3">ON FILE</text></g></g></g>`;
    }).join("");

    /* the press: seal plate on a rod, a sleeve under the arm, the arm, a column with two lamps */
    const hx = HC.x - HEAD / 2,
      hy = HC.y - HEAD / 2;
    const head = `<g data-head>${box(hx, hy, HEAD_Z, HEAD, HEAD, HEAD_H, "seal")}${box(
      HC.x - 6,
      HC.y - 6,
      HEAD_Z + HEAD_H,
      12,
      12,
      ARM_Z - HEAD_Z - HEAD_H + 4,
      "rod"
    )}</g>`;
    const sleeve = box(HC.x - 9, HC.y - 9, 76, 18, 18, ARM_Z - 76, "slv");
    const arm = box(HC.x - 12, HC.y - 10, ARM_Z, 170 - (HC.x - 12), 20, 10, "arm");
    const colX = 170,
      colY = HC.y - 18;
    const column =
      box(colX, colY, ZT, 26, 36, ARM_Z + 10 - ZT, "col") +
      `<g transform="${wall(colX, colY + 36, ARM_Z + 10)}"><circle cx="8" cy="10" r="4" fill="#e1eaf8" stroke="#a9c1e6" stroke-width=".7"/><circle cx="18" cy="10" r="4" fill="#e1eaf8" stroke="#a9c1e6" stroke-width=".7"/>
        <circle data-lamp="ok" cx="8" cy="10" r="2.8" style="fill:var(--ok)" opacity="0"/><circle data-lamp="bad" cx="18" cy="10" r="2.8" style="fill:var(--flag)" opacity="0"/>
        <rect x="5" y="24" width="16" height="1.6" rx=".8" fill="#c6d6ee"/><rect x="5" y="29" width="16" height="1.6" rx=".8" fill="#c6d6ee"/></g>`;

    const styles = `
      .is-ig-${uid} {
        display: block;
        width: 100%;
        height: auto;
        max-width: 100%;
        max-height: 100%;
        --accent: #4a8fdc;
        --navy: #1f4a8a;
        --ink: #1b4373;
        --flag: #e5484d;
        --ok: #2fa36b;
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
      }
      .is-ig-${uid} text { fill: var(--ink); }
      .is-ig-${uid} .tg { fill: #fff; }
      .is-ig-${uid} polygon { stroke-linejoin: round; }
      .is-ig-${uid} .tbl, .is-ig-${uid} .seal, .is-ig-${uid} .rod, .is-ig-${uid} .slv, .is-ig-${uid} .arm, .is-ig-${uid} .col { stroke: #8ea9d3; stroke-width: .7; }
      .is-ig-${uid} .tbl.t { fill: #f2f6fd; }
      .is-ig-${uid} .tbl.r { fill: #c6d6ee; }
      .is-ig-${uid} .tbl.l { fill: #dbe6f6; }
      .is-ig-${uid} .panel { stroke: #b9cdea; stroke-width: .6; }
      .is-ig-${uid} .seal.t { fill: #fff; }
      .is-ig-${uid} .seal.r { fill: #a9c1e6; }
      .is-ig-${uid} .seal.l { fill: #c8d9f2; }
      .is-ig-${uid} .rod.t { fill: #fff; }
      .is-ig-${uid} .rod.r { fill: #b9cdec; }
      .is-ig-${uid} .rod.l { fill: #d6e2f6; }
      .is-ig-${uid} .slv.t { fill: #fff; }
      .is-ig-${uid} .slv.r { fill: #c1d3ee; }
      .is-ig-${uid} .slv.l { fill: #dbe6f6; }
      .is-ig-${uid} .arm.t, .is-ig-${uid} .col.t { fill: #fff; }
      .is-ig-${uid} .arm.r, .is-ig-${uid} .col.r { fill: #c9d8ef; }
      .is-ig-${uid} .arm.l, .is-ig-${uid} .col.l { fill: #e3ebf8; }
      .is-ig-${uid} .paper { stroke: #aebbd0; stroke-width: .6; }
      .is-ig-${uid} .paper.t { fill: #f7f7f4; }
      .is-ig-${uid} .paper.r { fill: #e1e5ec; }
      .is-ig-${uid} .paper.l { fill: #d0d7e3; }
      .is-ig-${uid} .gl { stroke: #8fb0e0; stroke-width: .9; }
      .is-ig-${uid} .gl.t { fill: #fff; fill-opacity: .4; }
      .is-ig-${uid} .gl.r { fill: #e4eefd; fill-opacity: .55; }
      .is-ig-${uid} .gl.l { fill: #cadcf8; fill-opacity: .45; }
    `;

    target.innerHTML = `
      <style>${styles}</style>
      <svg class="is-ig-${uid}" viewBox="0 0 ${VW} ${VH}" role="img" aria-label="A signed contract arrives. A glass plate with the signature on file is laid over it and compared, the page is fingerprinted, then a notary press comes down: a genuine contract gets a green seal, a forged one is refused.">
        ${defs}
        <g transform="translate(${OX} ${OY})">
          ${shadow}${table}${sheets}${plates}${head}${sleeve}${arm}${column}
        </g>
      </svg>
    `;

    const svg = target.querySelector("svg")!;
    const $ = (s: string) => svg.querySelector(s) as SVGElement | null;
    const set = (el: Element | null, k: string, v: string | number) => {
      if (el) el.setAttribute(k, typeof v === "number" ? R(v).toString() : v);
    };

    const headEl = $("[data-head]");
    const lampOk = $('[data-lamp="ok"]');
    const lampBad = $('[data-lamp="bad"]');

    const E = CON.map((c, k) => ({
      sheet: $(`[data-sheet="${k}"]`),
      plate: $(`[data-plate="${k}"]`),
      trace: $(`[data-trace="${k}"]`),
      scan: $(`[data-scan="${k}"]`),
      tag: $(`[data-tag="${k}"]`),
      chip: $(`[data-chip="${k}"]`),
      seal: $(`[data-seal="${k}"]`),
      sealScale: $(`[data-seal="${k}"] [data-sealscale]`),
      bars: [0, 1, 2, 3, 4, 5, 6, 7].map((i) => $(`[data-bar="${k}-${i}"]`)),
    }));

    function frame(t: number) {
      let press = 0,
        ok = 0,
        bad = 0;

      CON.forEach((c, k) => {
        const e = E[k],
          lt = t - k * CY;

        /* the contract drops onto the table, and later slides off */
        const a = smooth(clamp(lt / T.in)),
          b = smooth(clamp((lt - T.out) / 1.0));
        set(e.sheet, "opacity", a * (1 - b));
        set(e.sheet, "transform", mv(-46 * b, 0, SHEET_DROP * (1 - a)));

        /* the plate with the signature on file lowers over the signature, and lifts away again */
        const pin = smooth(clamp((lt - T.plate) / 0.9)),
          pout = smooth(clamp((lt - T.platOut) / 0.6));
        set(e.plate, "opacity", pin * (1 - pout));
        set(e.plate, "transform", mv(0, 0, PLATE_LIFT * (1 - pin) + 30 * pout));

        /* the scan line compares as it goes; the trace follows it */
        const su = clamp((lt - T.scan0) / (T.scan1 - T.scan0)),
          sm = smooth(su);
        set(e.scan, "x", PU + (PWD - 1.2) * sm);
        set(e.scan, "opacity", clamp(Math.min(su, 1 - su) * 8) * 0.9);
        set(e.trace, "stroke-dashoffset", 1 - sm);

        /* verdict tag, then the fingerprint chip with its bars filling in */
        const out = 1 - smooth(clamp((lt - T.tagOut) / 0.4));
        set(e.tag, "opacity", smooth(clamp((lt - T.tag) / 0.4)) * out);
        set(e.chip, "opacity", smooth(clamp((lt - T.chip) / 0.4)));
        e.bars.forEach((r, i) =>
          set(r, "opacity", smooth(clamp((lt - T.chip - 0.2 - i * 0.07) / 0.2)))
        );

        /* the press: genuine goes all the way down and seals; forged stops short, shudders and backs off */
        const p0 = T.press0;
        if (c.ok) {
          const d = smooth(clamp((lt - p0) / 0.7)),
            up = smooth(clamp((lt - p0 - 1.0) / 0.7));
          press += d * (1 - up);
          const sf = smooth(clamp((lt - p0 - 0.65) / 0.3)),
            fade = 1 - smooth(clamp((lt - 7.6) / 0.5));
          set(e.seal, "opacity", sf);
          set(e.sealScale, "transform", `scale(${R(1 + 0.22 * (1 - sf))})`);
          ok += sf * fade;
        } else {
          const d = smooth(clamp((lt - p0) / 0.6)),
            up = smooth(clamp((lt - p0 - 1.1) / 0.6));
          const sh = clamp((lt - p0 - 0.6) / 0.5);
          press +=
            (0.62 * d +
              0.035 *
                Math.sin(48 * (lt - p0 - 0.6)) *
                sh *
                (1 - sh) *
                4 *
                (lt > p0 + 0.6 ? 1 : 0)) *
            (1 - up);
          const bf = smooth(clamp((lt - p0 - 0.9) / 0.3)),
            fade = 1 - smooth(clamp((lt - 7.6) / 0.5));
          set(e.seal, "opacity", bf);
          bad += bf * fade;
        }
      });

      set(headEl, "transform", mv(0, 0, -TRAVEL * press));
      set(lampOk, "opacity", ok);
      set(lampBad, "opacity", bad);
    }

    let raf = 0,
      t0 = 0,
      running = false,
      currentTime = 0,
      completedOnce = false;

    const tick = (now: number) => {
      if (!running) return;
      const realElapsed = (now - t0) / 1000;
      if (realElapsed >= INTEGRITY_ANIMATION_DURATION && !completedOnce) {
        completedOnce = true;
        onCompleteRef.current?.();
      }
      currentTime = (realElapsed * speed) % TOTAL;
      frame(currentTime);
      raf = requestAnimationFrame(tick);
    };

    const run = () => {
      if (running) return;
      running = true;
      t0 = performance.now() - (currentTime / speed) * 1000;
      raf = requestAnimationFrame(tick);
    };

    const stop = () => {
      running = false;
      cancelAnimationFrame(raf);
    };

    const still =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    frame(still ? 7 : 0);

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
  }, [speed]);

  return (
    <div
      ref={containerRef}
      className="relative flex h-full w-full items-center justify-center overflow-hidden"
      style={{ minHeight: "360px" }}
    />
  );
}
