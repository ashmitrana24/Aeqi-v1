"use client";

import React, { useEffect, useRef, useId, forwardRef, useImperativeHandle, useState } from "react";

export interface AeqiHybridProps {
  logo?: string;
  autoplay?: boolean;
  className?: string;
  onClick?: () => void;
}

export interface AeqiHybridRef {
  play: () => void;
  pause: () => void;
  seek: (t: number) => void;
  replay: () => void;
}

export const AeqiHybridDrawing = forwardRef<AeqiHybridRef, AeqiHybridProps>(
  function AeqiHybridDrawing(
    { logo, autoplay = true, className = "", onClick },
    ref
  ) {
    const containerRef = useRef<HTMLDivElement>(null);
    const apiRef = useRef<AeqiHybridRef | null>(null);
    const [isPaused, setIsPaused] = useState(false);
    const uniqueReactId = useId().replace(/:/g, "");

    useImperativeHandle(ref, () => ({
      play: () => apiRef.current?.play(),
      pause: () => apiRef.current?.pause(),
      seek: (t: number) => apiRef.current?.seek(t),
      replay: () => apiRef.current?.replay(),
    }));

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
      const poly = (a: [number, number][], cls: string, extra = "") =>
        `<polygon class="${cls}" ${extra} points="${pts(a)}"/>`;
      const flat = (x: number, y: number, z: number) => {
        const [e, f] = iso(x, y, z);
        return `matrix(${CF} .5 -${CF} .5 ${R(e)} ${R(f)})`;
      };

      /* a box: the two faces the camera sees plus the top; `tf` overrides top fill */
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
          poly([iso(x + w, y, z), iso(x + w, y + d, z), iso(x + w, y + d, t), iso(x + w, y, t)], k + " r") +
          poly([iso(x, y + d, z), iso(x + w, y + d, z), iso(x + w, y + d, t), iso(x, y + d, t)], k + " l") +
          poly(quad(x, y, w, d, t), k + " t", tf)
        );
      };

      /* the three edges and the back corner of a glass box behind its contents */
      const backEdges = (x: number, y: number, z: number, w: number, d: number, h: number) => {
        const a = iso(x, y, z),
          b = iso(x + w, y, z),
          c = iso(x, y + d, z),
          a2 = iso(x, y, z + h),
          b2 = iso(x + w, y, z + h),
          c2 = iso(x, y + d, z + h);
        const l = (p: [number, number], q: [number, number]) =>
          `<line x1="${R(p[0])}" y1="${R(p[1])}" x2="${R(q[0])}" y2="${R(q[1])}"/>`;
        return `<g class="gb">${l(a, a2)}${l(a, b)}${l(a, c)}${l(a2, b2)}${l(a2, c2)}</g>`;
      };

      /* a screen translation that equals a world move (dx, dy, dz) */
      const mv = (dx: number, dy: number, dz: number) => {
        const p = iso(dx, dy, dz);
        return `translate(${R(p[0])} ${R(p[1])})`;
      };

      /* ── world ────────────────────────────────────────────────────────────── */
      const BASE = 170,
        ZL = 158,
        LIFT_LID = 56,
        LIFT_SHEET = 30; // base size, lid height, how far each rises
      const TALL_DY = 36,
        TALL_DZ = 8,
        CLUS_DX = 52; // module slides
      const TOTAL = 10; // loop length, seconds

      const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
      const smooth = (u: number) => u * u * (3 - 2 * u);
      const stage = (p: number, a: number, b: number) => smooth(clamp((p - a) / (b - a)));

      const LOGO = `<g fill="none" stroke="var(--mark)" stroke-linecap="round" stroke-linejoin="round">
          <path d="M-16-6V-16H-6M6-16H16V-6M16 6V16H6M-6 16H-16V6" stroke-width="3"/></g>
          <rect x="-5.2" y="-5.2" width="10.4" height="10.4" rx="2.6" fill="var(--mark)" transform="rotate(45)"/>`;

      /* ── markup ───────────────────────────────────────────────────────────── */
      const VW = 520,
        VH = 470,
        OX = 260,
        OY = 254;
      const id = "ah-" + uniqueReactId;
      const u = (s: string) => `${id}-${s}`;

      const defs = `<defs>
        <style>
          .ah{display:block;width:100%;height:auto;
           --bg1:#fbe6d1;--bg2:#f6dcc0;--grid:#f6c394;--mark:#b98863;--post:#c4651c;
           font-family:ui-sans-serif,system-ui,sans-serif}
          .ah polygon{stroke-linejoin:round}
          .ah .base{stroke:#a9805f;stroke-width:.7}.ah .base.t{fill:#d2aa88}.ah .base.r{fill:#b58b69}.ah .base.l{fill:#c49a78}
          .ah .tier{stroke:#f1a363;stroke-width:.8}.ah .tier.t{fill:#ffd3ae;fill-opacity:.92}.ah .tier.r{fill:#ffb98a;fill-opacity:.9}.ah .tier.l{fill:#ffc79f;fill-opacity:.9}
          .ah .screw{fill:#a07650}
          .ah .gl{stroke:#d9ae83;stroke-width:.8}.ah .gl.t{fill:#fff;fill-opacity:.34}.ah .gl.r{fill:#fff;fill-opacity:.2}.ah .gl.l{fill:#fff;fill-opacity:.26}
          .ah .gb line{stroke:#dcb48c;stroke-width:.7;stroke-opacity:.7}
          .ah .pale{stroke:#ebcfb4;stroke-width:.6}.ah .pale.t{fill:#fff8f1}.ah .pale.r{fill:#f6e3d3}.ah .pale.l{fill:#fbeadc}
          .ah .slab{stroke:#eed2bb;stroke-width:.6}.ah .slab.t{fill:#fff6ee}.ah .slab.r{fill:#f8e0cf}.ah .slab.l{fill:#fdeadb}
          .ah .cream{stroke:#e6d1a0;stroke-width:.7}.ah .cream.t{fill:#faefcf}.ah .cream.r{fill:#eedcae}.ah .cream.l{fill:#f6e8c6}
          .ah .orange{stroke:#e8996a;stroke-width:.7}.ah .orange.t{fill:#f9c5a0}.ah .orange.r{fill:#eba274}.ah .orange.l{fill:#f4b48a}
          .ah .sheet{stroke:#f0b48c;stroke-width:.7}.ah .sheet.t{fill:#fcd9c2;fill-opacity:.62}.ah .sheet.r,.ah .sheet.l{fill:#f6c4a6;fill-opacity:.7}
          .ah .lid{stroke:#d9bf8a;stroke-width:.8}.ah .lid.r{fill:#e6d09c}.ah .lid.l{fill:#efdcae}
          .ah .bevel{fill:none;stroke:#d9c08c;stroke-width:.7;stroke-opacity:.8}
          .ah .post{stroke:var(--post);stroke-width:1.3;stroke-linecap:round}
        </style>
        <linearGradient id="${u("bg")}" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" style="stop-color:var(--bg1)"/>
          <stop offset="1" style="stop-color:var(--bg2)"/>
        </linearGradient>
        <radialGradient id="${u("glow")}" cx=".5" cy=".05" r=".8">
          <stop offset="0" stop-color="#fff" stop-opacity=".4"/>
          <stop offset="1" stop-color="#fff" stop-opacity="0"/>
        </radialGradient>
        <pattern id="${u("grid")}" width="50" height="50" patternUnits="userSpaceOnUse" x="12" y="20">
          <path d="M50 0H0V50" fill="none" stroke="var(--grid)" stroke-opacity=".5"/>
        </pattern>
        <linearGradient id="${u("lid")}" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#f9efd6"/>
          <stop offset="1" stop-color="#efdcb4"/>
        </linearGradient>
        <filter id="${u("blur")}" x="-30%" y="-30%" width="160%" height="160%">
          <feGaussianBlur stdDeviation="9"/>
        </filter>
      </defs>
      <rect width="${VW}" height="${VH}" fill="url(#${u("bg")})"/>
      <rect width="${VW}" height="${VH}" fill="url(#${u("glow")})"/>
      <rect width="${VW}" height="${VH}" fill="url(#${u("grid")})"/>`;

      const shadow = `<g filter="url(#${u("blur")})" opacity=".3">
        <polygon fill="#b9784a" points="${pts(quad(-6, -2, BASE + 14, BASE + 14, -14))}"/>
      </g>`;

      /* plinth: a brown base and three orange tiers */
      let screws = "";
      [
        [9, 9],
        [BASE - 9, 9],
        [BASE - 9, BASE - 9],
        [9, BASE - 9],
      ].forEach(([x, y]) => {
        const a = iso(x, y, 7.1);
        screws += `<circle cx="${R(a[0])}" cy="${R(a[1])}" r="1.1" class="screw"/>`;
      });
      const plinth =
        box(0, 0, 0, BASE, BASE, 7, "base") +
        screws +
        box(10, 10, 7, 150, 150, 8, "tier") +
        box(21, 21, 15, 128, 128, 8, "tier") +
        box(32, 32, 23, 106, 106, 8, "tier");

      /* tall module, left: glass box around a pale block */
      const TX = 38,
        TY = 44,
        TW = 28,
        TD = 74,
        ZB = 31,
        TH = 87;
      const tall = `<g data-tall>${backEdges(TX, TY, ZB, TW, TD, TH)}${box(
        TX + 6,
        TY + 6,
        ZB,
        16,
        62,
        58,
        "pale"
      )}${box(TX, TY, ZB, TW, TD, TH, "gl")}</g>`;

      /* cube module, right: glass box around pale slab, cream cube, orange cube */
      const GX = 74,
        GY = 38,
        GW = 62,
        GD = 62,
        GH = 73;
      const clus = `<g data-clus>${backEdges(GX, GY, ZB, GW, GD, GH)}${box(
        GX + 6,
        GY + 6,
        ZB,
        50,
        50,
        12,
        "slab"
      )}
        <g data-cream>${box(82, 54, 43, 26, 30, 26, "cream")}</g>
        <g data-orange>${box(108, 52, 43, 26, 26, 31, "orange")}</g>
        ${box(GX, GY, ZB, GW, GD, GH, "gl")}</g>`;

      /* corner posts */
      const postR = `<line data-post="r" class="post" opacity="0"/>`;
      const postL = `<line data-post="l" class="post" opacity="0"/>`;

      const DEFAULT_AEQI_LOGO = `
        <g transform="translate(0 -79.3) scale(0.21)" opacity=".92">
          <g transform="translate(-511.5 -480)">
            <path
              d="M511.5 331.5L707 439L511.5 555.5L316 439Z"
              fill="none"
              stroke="var(--mark)"
              stroke-width="40"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
            <path
              d="M316 538L511.5 655L707 538"
              fill="none"
              stroke="var(--mark)"
              stroke-width="40"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </g>
        </g>
      `;

      /* thin sheet and lid */
      const sheet = `<g data-sheet>${box(10, 10, ZL - 16, 150, 150, 1.2, "sheet")}</g>`;
      const lid = `<g data-lid>${box(
        0,
        0,
        ZL,
        BASE,
        BASE,
        6,
        "lid",
        `style="fill:url(#${u("lid")})"`
      )}
        ${poly(quad(9, 9, BASE - 18, BASE - 18, ZL + 6.1), "bevel")}
        ${logo || DEFAULT_AEQI_LOGO}
      </g>`;

      const svgMarkup = `${defs}<g transform="translate(${OX} ${OY})">${shadow}${plinth}${postR}${tall}${clus}${postL}${sheet}${lid}</g>`;

      target.innerHTML = `<svg class="ah" viewBox="0 0 ${VW} ${VH}" role="img" aria-label="A compact stack lifts apart into its modules, then settles back together.">${svgMarkup}</svg>`;

      const svg = target.querySelector<SVGSVGElement>("svg");
      if (!svg) return;

      const $ = <E extends Element = Element>(s: string) => svg.querySelector<E>(s);
      const lidEl = $<SVGGElement>("[data-lid]");
      const sheetEl = $<SVGGElement>("[data-sheet]");
      const tallEl = $<SVGGElement>("[data-tall]");
      const clusEl = $<SVGGElement>("[data-clus]");
      const creamEl = $<SVGGElement>("[data-cream]");
      const orangeEl = $<SVGGElement>("[data-orange]");
      const postREl = $<SVGLineElement>('[data-post="r"]');
      const postLEl = $<SVGLineElement>('[data-post="l"]');

      const set = (el: Element | null, k: string, v: number | string) => {
        if (!el) return;
        el.setAttribute(k, typeof v === "number" ? String(R(v)) : v);
      };

      function frame(t: number) {
        /* master progress p: 0 = together, 1 = apart */
        const p = smooth(clamp((t - 1.2) / 2.8)) - smooth(clamp((t - 6.0) / 2.8));
        const eLid = stage(p, 0, 0.7),
          eSheet = stage(p, 0.08, 0.75),
          eTall = stage(p, 0.3, 1),
          eClus = stage(p, 0.4, 1),
          eCube = stage(p, 0.62, 1),
          eFrame = stage(p, 0.45, 0.95);

        set(lidEl, "transform", mv(0, 0, LIFT_LID * eLid));
        set(sheetEl, "transform", mv(0, 0, LIFT_SHEET * eSheet));
        set(tallEl, "transform", mv(0, TALL_DY * eTall, TALL_DZ * eTall));
        set(clusEl, "transform", mv(CLUS_DX * eClus, 0, 0));
        set(creamEl, "transform", mv(0, 0, 8 * eCube));
        set(orangeEl, "transform", mv(0, 0, 16 * eCube));

        /* corner posts */
        const zTop = ZL + LIFT_LID * eLid;
        const posts: [SVGLineElement | null, number, number][] = [
          [postREl, BASE, 0],
          [postLEl, 0, BASE],
        ];
        posts.forEach(([el, x, y]) => {
          if (!el) return;
          const a = iso(x, y, 15);
          const b = iso(x, y, zTop);
          set(el, "x1", a[0]);
          set(el, "y1", a[1]);
          set(el, "x2", b[0]);
          set(el, "y2", b[1]);
          set(el, "opacity", eFrame);
        });
      }

      let raf = 0;
      let t0 = 0;
      let running = false;
      let frozen = false;
      let io: IntersectionObserver | null = null;
      let currentTime = 0;

      const tick = (now: number) => {
        if (!running) return;
        currentTime = ((now - t0) / 1000) % TOTAL;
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

      const api: AeqiHybridRef = {
        play() {
          frozen = false;
          setIsPaused(false);
          run();
        },
        pause() {
          frozen = true;
          setIsPaused(true);
          stop();
        },
        seek(t: number) {
          frozen = true;
          setIsPaused(true);
          stop();
          currentTime = t;
          frame(t);
        },
        replay() {
          frozen = false;
          setIsPaused(false);
          stop();
          currentTime = 0;
          run();
        },
      };

      apiRef.current = api;

      const still =
        typeof window !== "undefined" &&
        window.matchMedia &&
        window.matchMedia("(prefers-reduced-motion: reduce)").matches;

      frame(still ? 5 : 0);

      if (!still && autoplay) {
        if ("IntersectionObserver" in window) {
          io = new IntersectionObserver(
            (entries) => {
              if (entries[0].isIntersecting) {
                if (!frozen) run();
              } else {
                stop();
              }
            },
            { threshold: 0.25 }
          );
          io.observe(target);
        } else {
          run();
        }
      }

      return () => {
        stop();
        io?.disconnect();
        target.innerHTML = "";
      };
    }, [logo, autoplay, uniqueReactId]);

    const handleClick = () => {
      if (isPaused) {
        apiRef.current?.play();
      } else {
        apiRef.current?.pause();
      }
      onClick?.();
    };

    return (
      <div
        ref={containerRef}
        onClick={handleClick}
        className={`cursor-pointer select-none transition-transform duration-300 hover:scale-[1.01] active:scale-[0.99] ${className}`}
        title={isPaused ? "Click to resume animation" : "Click to pause animation"}
      />
    );
  }
);
