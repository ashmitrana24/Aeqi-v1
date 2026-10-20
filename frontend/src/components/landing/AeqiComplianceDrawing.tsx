"use client";

import React, { useEffect, useRef, useId, forwardRef, useImperativeHandle, useState } from "react";

export interface BadgeConfig {
  title: string;
  sub?: string;
  icon?: string;
}

export interface AeqiComplianceProps {
  badges?: BadgeConfig[];
  autoplay?: boolean;
  className?: string;
  onClick?: () => void;
}

export interface AeqiComplianceRef {
  play: () => void;
  pause: () => void;
  seek: (t: number) => void;
  replay: () => void;
}

const DEFAULT_BADGES: BadgeConfig[] = [
  { title: "HIPAA", icon: "caduceus" },
  { title: "GDPR", icon: "stars" },
  { title: "AICPA", sub: "SOC 2" },
];

export const AeqiComplianceDrawing = forwardRef<AeqiComplianceRef, AeqiComplianceProps>(
  function AeqiComplianceDrawing(
    { badges = DEFAULT_BADGES, autoplay = true, className = "", onClick },
    ref
  ) {
    const containerRef = useRef<HTMLDivElement>(null);
    const apiRef = useRef<AeqiComplianceRef | null>(null);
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

      const R = (v: number) => Math.round(v * 100) / 100;
      const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
      const smooth = (u: number) => u * u * (3 - 2 * u);
      const lerp = (a: number, b: number, u: number) => a + (b - a) * u;

      /* ── layout (the camera is level with the drum, tilted a little so the rims show as shallow ellipses) ── */
      const VW = 440,
        VH = 320;
      const CX = 220,
        W = 170,
        RY = 34; // drum: centre x, half width, half height of a rim
      const LY = 62,
        FY = 212; // y of the lid rim and of the floor rim
      const BASE_W = W + 4,
        BASE_H = 13; // plinth under the drum
      const CYB = 138; // badge centre height
      const RF = 47; // badge radius
      const D0 = 92,
        D1 = 119; // distance of the outer badges from the centre: together / apart
      const TOTAL = 10; // loop length, seconds
      const APART0 = 2.0,
        APART1 = 3.6,
        BACK0 = 6.0,
        BACK1 = 7.6;

      /* glyphs drawn inside the badge (centred on 0) */
      const star = (cx: number, cy: number, r: number) => {
        let d = "";
        for (let i = 0; i < 10; i++) {
          const a = -Math.PI / 2 + (i * Math.PI) / 5,
            rr = i % 2 ? r * 0.42 : r;
          d +=
            (i ? "L" : "M") +
            R(cx + rr * Math.cos(a)) +
            " " +
            R(cy + rr * Math.sin(a));
        }
        return `<path d="${d}Z" fill="#c49a78"/>`;
      };

      const ICON: Record<string, string> = {
        caduceus: `<g transform="translate(0 7) scale(1.75)" fill="none" stroke="#c49a78" stroke-width=".9" stroke-linecap="round" stroke-linejoin="round"><path d="M0 4V15"/>
          <path d="M0 6c-2-2.6-6-3-9.4-1 3.2.2 6 1 9.4 3M0 6c2-2.6 6-3 9.4-1-3.2.2-6 1-9.4 3"/>
          <path d="M-2.4 8.6c3.4.8 3.4 3 0 3.8 3.4.8 3.4 2.6 0 3"/><circle cx="0" cy="3.4" r="1" fill="#c49a78"/></g>`,
        stars: `<g transform="translate(0 12)">${[-12, -6, 0, 6, 12]
          .map((x) => star(x, 0, 3.4))
          .join("")}</g>`,
      };

      const id = "ac-" + uniqueReactId;
      const u = (s: string) => `${id}-${s}`;

      const defs = `<defs>
        <style>
          .ac-${uniqueReactId} {
            display: block;
            width: 100%;
            height: auto;
            --bg1: #fbe6d1;
            --bg2: #f6dcc0;
            --grid: #f6c394;
            --ring: #e7a56e;
            --ink: #4f4337;
            --soft: #c9a583;
            font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
          }
          .ac-${uniqueReactId} .bside { stroke: #a9805f; stroke-width: .7; }
          .ac-${uniqueReactId} .btop { stroke: #efc29f; stroke-width: .8; }
          .ac-${uniqueReactId} .bring { fill: none; stroke: #e8b48a; stroke-width: .7; stroke-opacity: .8; }
          .ac-${uniqueReactId} .well { stroke: #f1a363; stroke-width: .8; stroke-opacity: .6; }
          .ac-${uniqueReactId} .glass { stroke: none; }
          .ac-${uniqueReactId} .wall { fill: none; stroke: #e39a5e; stroke-width: .9; stroke-opacity: .8; }
          .ac-${uniqueReactId} .lid { stroke: #ecd3b8; stroke-width: .9; }
          .ac-${uniqueReactId} .lidin { fill: none; stroke: #fff; stroke-width: .8; stroke-opacity: .7; }
          .ac-${uniqueReactId} .rimf { fill: none; stroke: #fff; stroke-width: 1; stroke-opacity: .8; }
          .ac-${uniqueReactId} .hang { fill: none; stroke: #e39a5e; stroke-width: .9; stroke-opacity: .8; }
          .ac-${uniqueReactId} .ring { fill: none; stroke: var(--ring); }
          .ac-${uniqueReactId} .r1 { stroke-width: .9; }
          .ac-${uniqueReactId} .r2 { stroke-width: .7; }
          .ac-${uniqueReactId} .edge { fill: #dcbb92; }
          .ac-${uniqueReactId} .face { stroke: #ead2ad; stroke-width: .9; }
          .ac-${uniqueReactId} .inner { fill: none; stroke: #fff; stroke-width: .8; stroke-opacity: .75; }
          .ac-${uniqueReactId} .lb { fill: var(--ink); font-weight: 400; }
          .ac-${uniqueReactId} .sub { fill: var(--soft); font-weight: 500; }
        </style>
        <linearGradient id="${u("bg")}" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" style="stop-color:var(--bg1)"/>
          <stop offset="1" style="stop-color:var(--bg2)"/>
        </linearGradient>
        <radialGradient id="${u("glow")}" cx=".5" cy=".05" r=".8">
          <stop offset="0" stop-color="#fff" stop-opacity=".45"/>
          <stop offset="1" stop-color="#fff" stop-opacity="0"/>
        </radialGradient>
        <pattern id="${u("grid")}" width="50" height="50" patternUnits="userSpaceOnUse" x="12" y="18">
          <path d="M0 0H50M0 0V50" fill="none" style="stroke:var(--grid)" stroke-opacity=".5"/>
        </pattern>
        <filter id="${u("grain")}" x="0" y="0" width="100%" height="100%">
          <feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="7"/>
          <feColorMatrix values="0 0 0 0 .9  0 0 0 0 .55  0 0 0 0 .3  0 0 0 .55 0"/>
        </filter>
        <filter id="${u("blur")}" x="-20%" y="-60%" width="140%" height="220%">
          <feGaussianBlur stdDeviation="9"/>
        </filter>
        <filter id="${u("blur2")}" x="-40%" y="-120%" width="180%" height="340%">
          <feGaussianBlur stdDeviation="4"/>
        </filter>
        <linearGradient id="${u("side")}" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stop-color="#dcb293"/>
          <stop offset=".5" stop-color="#c9997a"/>
          <stop offset="1" stop-color="#b9876a"/>
        </linearGradient>
        <radialGradient id="${u("top")}" cx=".5" cy=".45" r=".7">
          <stop offset="0" stop-color="#ffe2c6"/>
          <stop offset="1" stop-color="#fbd0a8"/>
        </radialGradient>
        <linearGradient id="${u("well")}" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#ffe3cb"/>
          <stop offset=".55" stop-color="#ffd0a8"/>
          <stop offset="1" stop-color="#fbbf90"/>
        </linearGradient>
        <linearGradient id="${u("glass")}" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#fff" stop-opacity=".1"/>
          <stop offset=".7" stop-color="#fff" stop-opacity=".14"/>
          <stop offset="1" stop-color="#ffd3ad" stop-opacity=".4"/>
        </linearGradient>
        <linearGradient id="${u("sheen")}" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stop-color="#fff" stop-opacity=".4"/>
          <stop offset="1" stop-color="#fff" stop-opacity="0"/>
        </linearGradient>
        <radialGradient id="${u("lid")}" cx=".5" cy=".3" r=".9">
          <stop offset="0" stop-color="#fff" stop-opacity=".62"/>
          <stop offset="1" stop-color="#fff" stop-opacity=".3"/>
        </radialGradient>
        <radialGradient id="${u("face")}" cx=".36" cy=".28" r=".95">
          <stop offset="0" stop-color="#fffaf1"/>
          <stop offset=".62" stop-color="#f8ead4"/>
          <stop offset="1" stop-color="#ecd1ab"/>
        </radialGradient>
      </defs>
      <rect width="${VW}" height="${VH}" fill="url(#${u("bg")})"/>
      <rect width="${VW}" height="${VH}" fill="url(#${u("glow")})"/>
      <rect width="${VW}" height="${VH}" fill="url(#${u("grid")})"/>
      <rect width="${VW}" height="${VH}" filter="url(#${u("grain")})" opacity=".14"/>`;

      const L = CX - W,
        Rr = CX + W,
        BL = CX - BASE_W,
        BR = CX + BASE_W,
        BY = FY + 5,
        brx = BASE_W,
        bry = R((RY * BASE_W) / W);

      const shadow = `<ellipse cx="${CX}" cy="${
        BY + BASE_H + 8
      }" rx="${BASE_W + 18}" ry="${bry + 6}" filter="url(#${u(
        "blur"
      )})" opacity=".3" style="fill:#c98a5a"/>`;

      /* plinth: a tan side with a peach top, then the glowing floor of the drum */
      const base = `<path class="bside" style="fill:url(#${u(
        "side"
      )})" d="M${BL} ${BY}A${brx} ${bry} 0 0 0 ${BR} ${BY}L${BR} ${
        BY + BASE_H
      }A${brx} ${bry} 0 0 1 ${BL} ${BY + BASE_H}Z"/>
        <ellipse class="btop" style="fill:url(#${u(
          "top"
        )})" cx="${CX}" cy="${BY}" rx="${brx}" ry="${bry}"/>
        <ellipse class="bring" cx="${CX}" cy="${BY - 0.5}" rx="${W + 3}" ry="${RY + 1}"/>
        <ellipse class="well" style="fill:url(#${u(
          "well"
        )})" cx="${CX}" cy="${FY}" rx="${W - 2}" ry="${RY - 2}"/>`;

      const shadows = badges
        .map(
          (b, i) =>
            `<ellipse data-shadow="${i}" cx="0" cy="${FY - 2}" rx="${
              RF * 0.8
            }" ry="8" filter="url(#${u(
              "blur2"
            )})" style="fill:#b3744a" opacity=".2"/>`
        )
        .join("");

      const glassBack = `<path class="glass" style="fill:url(#${u(
        "glass"
      )})" d="M${L} ${LY}L${L} ${FY}A${W} ${RY} 0 0 0 ${Rr} ${FY}L${Rr} ${LY}A${W} ${RY} 0 0 0 ${L} ${LY}Z"/>`;

      /* each badge: hanging line, two rings, a face with a hint of thickness, and its label */
      const coin = (b: BadgeConfig, i: number) => {
        const label = `<text class="lb" y="${
          b.sub ? -7 : -8
        }" font-size="15" text-anchor="middle" letter-spacing=".3">${b.title}</text>`;
        const sub = b.sub
          ? `<text class="sub" y="14" font-size="11.5" text-anchor="middle" letter-spacing=".3">${b.sub}</text>`
          : "";
        return `<g data-badge="${i}">
          <path data-line="${i}" class="hang" d="M0 0V0"/>
          <g data-pos="${i}">
            <circle data-ring="${i}" r="${RF + 14}" class="ring r1"/>
            <circle cy="2.6" r="${RF}" class="edge"/><circle r="${RF}" style="fill:url(#${u(
          "face"
        )})" class="face"/><circle r="${RF - 5}" class="inner"/>
            ${label}${sub}${b.icon ? ICON[b.icon] || "" : ""}
          </g></g>`;
      };

      const glassFront = `<path class="sheen" style="fill:url(#${u(
        "sheen"
      )})" d="M${L + 3} ${LY + 6}L${L + 3} ${FY - 2}L${L + 11} ${FY - 2}L${L + 11} ${
        LY + 8
      }Z"/>
        <path class="wall" d="M${L} ${LY}L${L} ${FY}M${Rr} ${LY}L${Rr} ${FY}M${L} ${FY}A${W} ${RY} 0 0 0 ${Rr} ${FY}"/>
        <ellipse class="lid" style="fill:url(#${u(
          "lid"
        )})" cx="${CX}" cy="${LY}" rx="${W}" ry="${RY}"/><ellipse class="lidin" cx="${CX}" cy="${
        LY + 0.5
      }" rx="${W - 4}" ry="${RY - 3}"/>
        <path class="rimf" d="M${L} ${LY}A${W} ${RY} 0 0 0 ${Rr} ${LY}"/>`;

      target.innerHTML = `<svg class="ac-${uniqueReactId}" viewBox="0 0 ${VW} ${VH}" role="img" aria-label="Three compliance badges, ${badges
        .map((b) => b.sub || b.title)
        .join(", ")}, hang together inside a glass drum, drift apart, then come back together.">
        ${defs}${shadow}${base}${shadows}${glassBack}${badges.map(coin).join("")}${glassFront}
      </svg>`;

      const svg = target.querySelector("svg")!;
      const $ = (s: string) => svg.querySelector(s) as SVGElement | null;
      const set = (el: Element | null, k: string, v: string | number) => {
        if (el) el.setAttribute(k, typeof v === "number" ? R(v).toString() : v);
      };

      const els = badges.map((b, i) => ({
        g: $(`[data-badge="${i}"]`),
        pos: $(`[data-pos="${i}"]`),
        line: $(`[data-line="${i}"]`),
        shadow: $(`[data-shadow="${i}"]`),
        ring: $(`[data-ring="${i}"]`),
      }));

      /* the centre badge is drawn last so it overlaps its neighbours' rings */
      if (els[0]?.g?.parentNode) {
        const parent = els[0].g.parentNode;
        [0, 2, 1].forEach((i) => {
          if (els[i]?.g) parent.appendChild(els[i].g!);
        });
      }
      const side = [-1, 0, 1];

      function frame(t: number) {
        const sep =
          smooth(clamp((t - APART0) / (APART1 - APART0))) -
          smooth(clamp((t - BACK0) / (BACK1 - BACK0)));
        const d = lerp(D0, D1, sep),
          ph = (2 * Math.PI * t) / TOTAL;

        badges.forEach((b, i) => {
          const e = els[i];
          if (!e) return;
          const x = CX + side[i] * d,
            y = CYB + 3.2 * Math.sin(ph + i * 2.1);
          set(e.pos, "transform", `translate(${R(x)} ${R(y)})`);
          set(e.shadow, "transform", `translate(${R(x)} 0)`);
          set(e.shadow, "opacity", 0.2 - 0.05 * Math.sin(ph + i * 2.1));

          /* thin line from the lid down to the outer badges */
          if (i === 1) {
            set(e.line, "d", "M0 0V0");
          } else {
            const ly =
              LY + RY * Math.sqrt(Math.max(0, 1 - Math.pow((x - CX) / W, 2)));
            set(e.line, "d", `M${R(x)} ${R(ly)}V${R(y - RF - 14)}`);
          }
          const pulse = 1.6 * Math.sin(2 * ph + i * 1.7),
            ro = 0.62 + 0.3 * sep;
          set(e.ring, "r", RF + 14 + pulse * 0.6);
          set(e.ring, "opacity", ro);
        });
      }

      let raf = 0,
        t0 = 0,
        running = false,
        frozen = false,
        io: IntersectionObserver | null = null,
        currentTime = 0;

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

      const api: AeqiComplianceRef = {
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

      frame(still ? 4.5 : 0);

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
    }, [badges, autoplay, uniqueReactId]);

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
