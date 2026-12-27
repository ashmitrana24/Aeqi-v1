"use client";

import React, { useEffect, useRef } from "react";

export interface HeroIsometricDrawingProps {
  className?: string;
  zoom?: number;
  hideBorder?: boolean;
}

export function HeroIsometricDrawing({
  className = "",
  zoom = 1,
  hideBorder = false,
}: HeroIsometricDrawingProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const target = containerRef.current;
    if (!target) return;

    /* ── camera ───────────────────────────────────────────────────────────── */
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

    /* ── world ────────────────────────────────────────────────────────────── */
    const W = 200,
      D = 250;
    const ZP = 14,
      ZG = 126,
      GH = 14,
      ZR = 270,
      RH = 6;
    const PAGE_TOP = ZP + 1.6,
      GLASS_TOP = ZG + GH,
      REP_TOP = ZR + RH;
    const CW = 62,
      CD = 34;
    const TRACK = 72;

    interface Finding {
      line: number | "sig";
      name: string;
      t1: string;
      t2: string;
      n: number;
      sev: number;
      y?: number;
      t?: number;
      land?: number;
      row?: number;
    }

    const FIND: Finding[] = [
      { line: 1, name: "Disputes", t1: "DISPUTE", t2: "&sect;4 vs &sect;9 clash", n: 2, sev: 0.62 },
      { line: 3, name: "Errors", t1: "ERROR", t2: "Total &ne; items", n: 3, sev: 0.8 },
      { line: 5, name: "Edits", t1: "EDIT", t2: "Late change &sect;6", n: 1, sev: 0.4 },
      { line: 7, name: "Tampering", t1: "TAMPER", t2: "Hidden text", n: 1, sev: 0.55 },
      { line: "sig", name: "Signature", t1: "SIGNATURE", t2: "Edited after", n: 1, sev: 0.92 },
    ];
    const SCORE = 78;
    const LINES = 10,
      LY = (i: number) => 40 + i * 17,
      SIG_Y = 226;
    const LEN1 = [150, 142, 150, 126, 150, 138, 150, 118, 146, 150];
    const LEN2 = [88, 64, 120, 40, 96, 72, 52, 104, 80, 60];

    const ENTER = 1.3,
      SCAN0 = 1.8,
      SCAN_DUR = 5.6,
      EXIT0 = 12.3,
      TOTAL = 13.4;
    FIND.forEach((f, k) => {
      f.y = f.line === "sig" ? SIG_Y : LY(f.line) + 5;
      f.t = SCAN0 + (f.y / D) * SCAN_DUR;
      f.land = f.t + 2.1;
      f.row = 58 + k * 29;
    });
    const LAST = Math.max(...FIND.map((f) => f.land || 0));

    const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
    const lerp = (a: number, b: number, u: number) => a + (b - a) * u;
    const easeOut = (u: number) => 1 - Math.pow(1 - u, 3);
    const easeIO = (u: number) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
    const BASE = [198, 217, 244],
      SCANNED = [160, 190, 233],
      DEEP = [42, 99, 176],
      INK = [27, 67, 115];
    const mix = (a: number[], b: number[], u: number) =>
      `rgb(${a.map((v, i) => Math.round(lerp(v, b[i], u))).join(",")})`;
    const AEQI_DIAMOND = "M0 -22L22 -10L0 2L-22 -10Z";
    const AEQI_CHEVRON = "M-22 5L0 17L22 5";

    const OX = 360 + (D * C - W * C) / 2,
      OY = 312;

    function markup(id: string) {
      const u = (s: string) => `${id}-${s}`;

      const defs = `<defs>
        <filter id="${u("blur")}" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="14"/></filter>
      </defs>`;

      const shadow = `<g filter="url(#${u("blur")})" opacity=".22"><polygon fill="#1d4e8f" points="${pts(quad(-2, 14, W + 6, D + 20, -6))}"/></g>`;

      const under = (z: number, dy: number, by: number) =>
        slab(0, dy, W, D, z, 1.6, "paper") +
        `<g transform="${flat(0, 0, z + 1.7)}" fill="#d2dcec">
           <rect x="18" y="${by}" width="104" height="3" rx="1.4"/><rect x="132" y="${by}" width="40" height="3" rx="1.4"/>
           <circle cx="9" cy="${by + 1.5}" r="1.5"/><circle cx="191" cy="${by + 1.5}" r="1.5"/></g>`;
      const pagesUnder = under(0, 24, D + 17) + under(7, 12, D + 5);

      let sheet = `<text x="18" y="24" font-size="8.5" font-weight="700">SERVICE AGREEMENT</text>
                <rect x="18" y="29" width="164" height=".8" fill="var(--ink)" fill-opacity=".3"/>`;
      for (let i = 0; i < LINES; i++) {
        const y = LY(i);
        sheet += `<g data-line="${i}"><rect x="18" y="${y}" width="6" height="6" rx="1.2" fill="var(--accent)" fill-opacity=".55"/>
          <rect class="b" x="30" y="${y}" width="${LEN1[i]}" height="3.4" rx="1.3" fill="rgb(${BASE.join(",")})"/>
          <rect class="b" x="30" y="${y + 6}" width="${LEN2[i]}" height="3.4" rx="1.3" fill="rgb(${BASE.join(",")})"/></g>`;
      }
      sheet += `<text x="18" y="212" font-size="5" opacity=".55">SIGNATURE</text>
        <rect x="18" y="238" width="96" height=".8" fill="var(--ink)" fill-opacity=".4"/>
        <path data-sig d="M22 232c4-14 7 4 11-6s6 10 10 0 5-8 9 2 6 4 10-4 7 6 12 2 6-9 10-4" fill="none" stroke="rgb(${INK.join(",")})" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>
        <rect x="132" y="233" width="50" height="3.4" rx="1.3" fill="rgb(${BASE.join(",")})"/>`;

      let halos = "";
      FIND.forEach((f, k) => {
        const [y, h, w] = f.line === "sig" ? [206, 40, 112] : [LY(f.line as number) - 4, 18, 174];
        halos += `<rect data-halo="${k}" x="13" y="${y}" width="${w}" height="${h}" rx="3" fill="var(--deep)" fill-opacity=".09" stroke="var(--deep)" stroke-width="1" opacity="0"/>`;
      });
      const page = `<g data-page opacity="0">${slab(0, 0, W, D, ZP, 1.6, "paper")}<g transform="${flat(0, 0, PAGE_TOP + 0.1)}">${halos}${sheet}</g></g>`;

      const z0 = PAGE_TOP + 0.2,
        N = 10;
      let curtain = "";
      for (let k = 0; k < N; k++) {
        const za = z0 + ((ZG - z0) * k) / N,
          zb = z0 + ((ZG - z0) * (k + 1)) / N;
        curtain += `<polygon fill="#5b9ae6" fill-opacity="${R(0.36 * Math.pow(1 - k / N, 1.7))}" points="${pts([iso(0, 0, za), iso(W, 0, za), iso(W, 0, zb), iso(0, 0, zb)])}"/>`;
      }
      const beam = `<g data-beam opacity="0">${curtain}
        <polygon fill="#fff" fill-opacity=".85" stroke="#3f86d8" stroke-width="1" points="${pts(quad(0, 0, W, 3, PAGE_TOP + 0.3))}"/></g>`;

      const corners = [
        [0, D],
        [W, D],
        [W, 0],
      ];
      const rods = (za: number, zb: number, cls: string) =>
        `<g class="guide ${cls}">${corners
          .map(([x, y]) => {
            const a = iso(x, y, za),
              b = iso(x, y, zb);
            return `<line x1="${R(a[0])}" y1="${R(a[1])}" x2="${R(b[0])}" y2="${R(b[1])}"/>`;
          })
          .join("")}</g>`;

      const cards = FIND.map(
        (f, k) =>
          `<g data-card="${k}" style="display:none">${slab(0, 0, CW, CD, 0, 2, "card")}
          <g transform="${flat(0, 0, 2.1)}"><rect width="3" height="${CD}" fill="var(--deep)"/>
          <text x="8" y="13" font-size="6.6" font-weight="700">${f.t1}</text>
          <text x="8" y="25" font-size="5.4" opacity=".8">${f.t2}</text></g></g>`
      ).join("");

      const glass =
        slab(0, 0, W, D, ZG, GH, "glass") +
        poly(quad(10, 10, W - 20, D - 20, GLASS_TOP + 0.2), "inset") +
        `<g transform="${flat(W / 2, D / 2, GLASS_TOP + 0.4)}"><g data-logo>
          <path d="${AEQI_DIAMOND}" fill="rgba(255,255,255,0.25)" stroke="var(--accent)" stroke-width="2.6" stroke-linejoin="round"/>
          <path d="${AEQI_CHEVRON}" fill="none" stroke="var(--accent)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
        </g></g>`;

      let rep = `<rect x="16" y="15" width="15" height="15" rx="3.5" fill="var(--accent)"/>
        <path d="M19.6 22.6l3 3 5-6" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>
        <text x="38" y="26" font-size="9" font-weight="700">CONTRACT REPORT</text>
        <text data-status x="186" y="26" font-size="5.6" font-weight="700" text-anchor="end" fill="var(--deep)" style="fill:var(--deep)">WAITING</text>
        <rect x="14" y="36" width="172" height=".7" fill="var(--ink)" fill-opacity=".25"/>`;
      FIND.forEach((f) => {
        rep += `<g data-row><text data-lbl x="16" y="${(f.row || 0) + 7}" font-size="7" opacity=".38">${f.name}</text>
          <rect x="88" y="${(f.row || 0) + 1}" width="${TRACK}" height="7" rx="3.2" fill="#d7e3f6"/>
          <rect data-fill x="88" y="${(f.row || 0) + 1}" width="0" height="7" rx="3.2" fill="var(--deep)"/>
          <text data-cnt x="184" y="${(f.row || 0) + 7.4}" font-size="8" font-weight="700" text-anchor="end" opacity="0">${f.n}</text></g>`;
      });
      rep += `<rect x="14" y="198" width="172" height=".7" fill="var(--ink)" fill-opacity=".25"/>
        <text x="16" y="214" font-size="6.5">INTEGRITY SCORE</text>
        <text data-score x="184" y="215" font-size="10" font-weight="700" text-anchor="end">0</text>
        <rect x="16" y="222" width="168" height="8" rx="3.6" fill="#d7e3f6"/>
        <rect data-scorefill x="16" y="222" width="0" height="8" rx="3.6" fill="var(--deep)"/>`;
      const report =
        slab(0, 0, W, D, ZR, RH, "rep") +
        `<g data-rep opacity="0" transform="${flat(0, 0, REP_TOP + 0.3)}">${rep}</g>`;

      return `${defs}<g transform="translate(${R(OX)} ${OY})">
        ${shadow}${pagesUnder}${page}${beam}${rods(PAGE_TOP, ZG, "")}
        <g data-below>${cards}</g>${glass}${rods(GLASS_TOP, ZR, "up")}<g data-above></g>${report}</g>`;
    }

    const CSS = `
.cg{display:block;width:100%;height:auto;overflow:visible;
 --bg1:#cfe0f9;--bg2:#a9c8f1;--edge:#1d4e8f;--glass:#8db6ee;--accent:#4a8fdc;--deep:#2a63b0;--ink:#1b4373;
 --paper:#fbfcfd;--paper-r:#e3e9f3;--paper-l:#d2dbe8;
 font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace}
.cg text{fill:var(--ink)}
.cg .paper{stroke:#b3c2d9;stroke-width:.6;stroke-linejoin:round}
.cg .paper.t{fill:var(--paper)}.cg .paper.r{fill:var(--paper-r)}.cg .paper.l{fill:var(--paper-l)}
.cg .glass{fill:var(--glass);stroke:var(--edge);stroke-width:.9;stroke-linejoin:round}
.cg .glass.t{fill-opacity:.36}.cg .glass.r{fill-opacity:.58}.cg .glass.l{fill-opacity:.28}
.cg .inset{fill:none;stroke:var(--edge);stroke-opacity:.35;stroke-width:.7}
.cg .rep{stroke:#8fabd3;stroke-width:.8;stroke-linejoin:round}
.cg .rep.t{fill:#fff;fill-opacity:.84}.cg .rep.r{fill:#d3e1f5;fill-opacity:.92}.cg .rep.l{fill:#c2d4ee;fill-opacity:.92}
.cg .card{stroke:var(--edge);stroke-width:.7;stroke-linejoin:round}
.cg .card.t{fill:#fff}.cg .card.r{fill:#c4d6f1}.cg .card.l{fill:#d8e4f6}
.cg .guide line{stroke:var(--edge);stroke-width:.8;stroke-dasharray:3 3;stroke-opacity:.7}
.cg .guide.up line{stroke-opacity:.35}`;

    if (!document.getElementById("cg-style")) {
      const s = document.createElement("style");
      s.id = "cg-style";
      s.textContent = CSS;
      document.head.appendChild(s);
    }

    const id = "cg-" + Math.random().toString(36).substring(2, 9);
    target.innerHTML = `<svg class="cg" viewBox="15 -15 690 620" role="img" aria-label="A contract is uploaded, checked from top to bottom, and turned into a report.">${markup(id)}</svg>`;
    const svg = target.firstElementChild as SVGSVGElement;
    if (!svg) return;

    const $ = (s: string) => svg.querySelector(s) as SVGElement | null;
    const $$ = (s: string) => Array.from(svg.querySelectorAll(s)) as SVGElement[];

    const page = $("[data-page]");
    const beam = $("[data-beam]");
    const logo = $("[data-logo]");
    const rep = $("[data-rep]");
    const bars = $$("[data-line]").map((g) => Array.from(g.querySelectorAll(".b")) as SVGElement[]);
    const halos = $$("[data-halo]");
    const sig = $("[data-sig]");
    const flagOf = (i: number) => FIND.findIndex((f) => f.line === i);
    const cards = $$("[data-card]");
    const below = $("[data-below]");
    const above = $("[data-above]");
    const rows = $$("[data-row]").map((g) => ({
      lbl: g.querySelector("[data-lbl]") as SVGElement | null,
      fill: g.querySelector("[data-fill]") as SVGElement | null,
      cnt: g.querySelector("[data-cnt]") as SVGElement | null,
    }));
    const status = $("[data-status]");
    const score = $("[data-score]");
    const scoreFill = $("[data-scorefill]");

    let lastScore = -1;
    let lastStatus = "";
    const set = (el: SVGElement | null, k: string, v: number | string) => {
      if (el) el.setAttribute(k, typeof v === "number" ? R(v).toString() : v);
    };

    function frame(t: number) {
      const eu = easeOut(clamp(t / ENTER));
      const xu = easeIO(clamp((t - EXIT0) / 0.9));
      const [px, py] = iso(
        -90 * (1 - eu) + 90 * xu,
        90 * (1 - eu) - 90 * xu,
        30 * (1 - eu) + 30 * xu
      );
      set(page, "transform", `translate(${R(px)} ${R(py)})`);
      set(page, "opacity", clamp(eu * 2.2) * (1 - clamp((xu - 0.3) / 0.7)));

      const yb = clamp((t - SCAN0) / SCAN_DUR) * D;
      const bo = clamp((t - SCAN0 + 0.25) / 0.3) * (1 - clamp((t - SCAN0 - SCAN_DUR) / 0.5));
      set(beam, "transform", `translate(${R(-yb * C)} ${R(yb * 0.5)})`);
      set(beam, "opacity", bo);
      set(logo, "transform", `scale(${R(1 + 0.05 * Math.sin(t * 5) * bo)})`);

      bars.forEach((pair, i) => {
        const a = clamp((yb - LY(i)) / 14);
        const fl = flagOf(i) >= 0;
        const col = fl ? mix(BASE, DEEP, a) : mix(BASE, SCANNED, a * 0.9);
        pair.forEach((b) => set(b, "fill", col));
      });
      FIND.forEach((f, k) => set(halos[k], "opacity", clamp((yb - ((f.y || 0) - 8)) / 14)));
      set(sig, "stroke", mix(INK, DEEP, clamp((yb - 214) / 14)));

      FIND.forEach((f, k) => {
        const s = t - (f.t || 0);
        const card = cards[k];
        if (!card) return;
        if (s < 0 || s > 2.6) {
          card.style.display = "none";
          return;
        }
        const pop = easeOut(clamp(s / 0.45));
        const fly = easeIO(clamp((s - 0.9) / 1.3));
        const z = lerp(lerp(PAGE_TOP + 1, 44, pop), ZR - 2, fly) + 14 * Math.sin(Math.PI * fly);
        const y = lerp((f.y || 0) - CD / 2, (f.row || 0) + 4 - CD / 2, fly);
        const sc = lerp(0.55, 1, pop) * lerp(1, 0.85, fly);
        const [wx, wy] = iso((W - CW) / 2, y, z);
        const [cx, cy] = iso(CW / 2, CD / 2, 0);
        card.style.display = "";
        set(
          card,
          "transform",
          `translate(${R(wx)} ${R(wy)}) translate(${R(cx)} ${R(cy)}) scale(${R(sc)}) translate(${R(-cx)} ${R(-cy)})`
        );
        set(card, "opacity", pop * (1 - clamp((s - 2.2) / 0.35)));
        const home = z > GLASS_TOP + 1 ? above : below;
        if (home && card.parentNode !== home) home.appendChild(card);
      });

      set(rep, "opacity", clamp(t / 0.8) * (1 - xu));
      FIND.forEach((f, k) => {
        const r = easeOut(clamp((t - (f.land || 0) + 0.2) / 0.7));
        set(rows[k]?.fill ?? null, "width", r * f.sev * TRACK);
        set(rows[k]?.lbl ?? null, "opacity", 0.38 + 0.62 * r);
        set(rows[k]?.cnt ?? null, "opacity", r);
      });
      const sv = Math.round(easeOut(clamp((t - LAST - 0.1) / 1.2)) * SCORE);
      if (sv !== lastScore && score) {
        lastScore = sv;
        score.textContent = sv.toString();
        set(scoreFill, "width", (168 * sv) / 100);
      }
      const st = t < SCAN0 ? "WAITING" : t < LAST + 0.1 ? "SCANNING" : "COMPLETE";
      if (st !== lastStatus && status) {
        lastStatus = st;
        status.textContent = st;
      }
    }

    let raf = 0;
    let t0 = 0;
    let running = false;
    const tick = (now: number) => {
      if (!running) return;
      frame(((now - t0) / 1000) % TOTAL);
      raf = requestAnimationFrame(tick);
    };
    const play = () => {
      if (running) return;
      running = true;
      t0 = performance.now();
      raf = requestAnimationFrame(tick);
    };
    const pause = () => {
      running = false;
      cancelAnimationFrame(raf);
    };

    const still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    frame(still ? 11.6 : 0);

    let io: IntersectionObserver | null = null;
    if (!still) {
      io =
        "IntersectionObserver" in window
          ? new IntersectionObserver((entries) => {
              if (entries[0].isIntersecting) play();
              else pause();
            })
          : null;
      if (io) io.observe(target);
      else play();
    }

    return () => {
      pause();
      if (io) io.disconnect();
      target.innerHTML = "";
    };
  }, []);

  return (
    <div
      className={`relative flex h-full w-full flex-col items-center justify-center select-none ${
        hideBorder
          ? "overflow-visible"
          : "min-h-[480px] lg:min-h-[560px] overflow-hidden rounded-xs border border-[#C6D2E2] border-dashed p-4"
      } ${className}`}
    >
      {/* Blueprint Grid Background (only shown when standalone, omitted when embedded in page with its own grid) */}
      {!hideBorder && (
        <>
          <div
            className="absolute inset-0 pointer-events-none"
            style={{
              backgroundColor: "#eaf2fd",
              backgroundImage: `
                radial-gradient(circle at 50% 48%, rgba(255, 255, 255, 0.85) 0%, rgba(219, 234, 254, 0.4) 60%, rgba(191, 219, 254, 0.7) 100%),
                linear-gradient(to right, rgba(147, 197, 253, 0.35) 1px, transparent 1px),
                linear-gradient(to bottom, rgba(147, 197, 253, 0.35) 1px, transparent 1px)
              `,
              backgroundSize: "100% 100%, 28px 28px, 28px 28px",
            }}
          />
          <div className="absolute inset-0 bg-gradient-to-tr from-blue-100/40 via-transparent to-white/60 pointer-events-none" />
        </>
      )}

      {/* Container where the isometric engine mounts */}
      <div
        ref={containerRef}
        style={zoom !== 1 ? { transform: `scale(${zoom})`, transformOrigin: "center" } : undefined}
        className="relative z-10 flex h-full w-full items-center justify-center max-w-[740px] overflow-visible"
      />

      {/* Blueprint Technical Corner Marks */}
      {!hideBorder && (
        <>
          <div className="absolute top-2.5 left-2.5 size-2.5 border-t border-l border-blue-400 pointer-events-none" />
          <div className="absolute top-2.5 right-2.5 size-2.5 border-t border-r border-blue-400 pointer-events-none" />
          <div className="absolute bottom-2.5 left-2.5 size-2.5 border-b border-l border-blue-400 pointer-events-none" />
          <div className="absolute bottom-2.5 right-2.5 size-2.5 border-b border-r border-blue-400 pointer-events-none" />
        </>
      )}
    </div>
  );
}
