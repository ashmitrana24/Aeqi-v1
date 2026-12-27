"use client";

import React, { useEffect, useRef } from "react";

export const CONFIDENCE_ANIMATION_SPEED = 1.75;

interface ConfidenceIsometricScanProps {
  score?: number;
  outOf?: number;
  loop?: number;
  speed?: number;
  onComplete?: () => void;
}

export function ConfidenceIsometricScan({
  score = 48,
  outOf = 100,
  loop = 14,
  speed = CONFIDENCE_ANIMATION_SPEED,
  onComplete,
}: ConfidenceIsometricScanProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const onCompleteRef = useRef(onComplete);

  useEffect(() => {
    onCompleteRef.current = onComplete;
  }, [onComplete]);

  useEffect(() => {
    const root = containerRef.current;
    if (!root) return;

    const uid = Math.random().toString(36).substring(2, 9);
    const F = 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';

    const TX = {
      blurry: "Hidden text found",
      review: "Checking...",
      title: "Integrity score",
      label: "Score",
      missing: "Clause 7 missing",
    };

    const SCORE = score ?? 48;
    const OUT = outOf ?? 100;
    const T = loop ?? 14;
    const MAG = 1.5;

    const clamp = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
    const ease = (v: number) => {
      v = clamp(v);
      return v < 0.5 ? 4 * v * v * v : 1 - Math.pow(-2 * v + 2, 3) / 2;
    };
    const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

    const W = (t: string, mn: number) => Math.max(mn, Math.round(t.length * 6.7 + 26));
    const wB = W(TX.blurry, 138);
    const wR = W(TX.review, 86);
    const wM = W(TX.missing, 94);
    const wC = Math.max(152, W(TX.title, 120) + 24);
    const xC = 543 - wC;

    // Bulletproof SVG with explicit presentation attributes on every element
    // so <use> cloning never falls back to black fill in any browser
    let s = `<svg viewBox="0 0 585 357" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" role="presentation" style="position:absolute;inset:0;width:100%;height:100%;overflow:visible;">
      <defs>
        <filter id="bl${uid}" x="-5%" y="-100%" width="110%" height="300%"><feGaussianBlur stdDeviation=".7"/></filter>
        <filter id="sb${uid}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="4"/></filter>
        <linearGradient id="gt${uid}" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#ffffff" stop-opacity="0.32"/>
          <stop offset="60%" stop-color="#e8f1fe" stop-opacity="0.2"/>
          <stop offset="100%" stop-color="#bfdbfe" stop-opacity="0.35"/>
        </linearGradient>
        <clipPath id="lc${uid}"><circle cx="0" cy="0" r="62"/></clipPath>
      </defs>`;

    /* Document Group (Re-used by <use> inside the magnifier lens) */
    s += `<g id="doc${uid}">
      <!-- Page drop shadow / bottom edge -->
      <path d="M37 40H142L157 54H305V325H37Z" fill="#cfcdcb"/>
      <!-- Main Page Sheet -->
      <path d="M37 38H142L157 52H305V322H37Z" fill="#ffffff" stroke="#a1a19f" stroke-width="1.3" stroke-linejoin="round"/>
      
      <!-- Binder punched holes -->
      <rect x="45" y="46" width="6" height="8" rx="2" fill="#e5e2e0" stroke="#cfcbc8" stroke-width="1"/>
      <rect x="45" y="60" width="6" height="8" rx="2" fill="#e5e2e0" stroke="#cfcbc8" stroke-width="1"/>
      <rect x="45" y="163" width="6" height="8" rx="2" fill="#e5e2e0" stroke="#cfcbc8" stroke-width="1"/>
      <rect x="45" y="176" width="6" height="8" rx="2" fill="#e5e2e0" stroke="#cfcbc8" stroke-width="1"/>
      <rect x="45" y="189" width="6" height="8" rx="2" fill="#e5e2e0" stroke="#cfcbc8" stroke-width="1"/>
      <rect x="45" y="291" width="6" height="8" rx="2" fill="#e5e2e0" stroke="#cfcbc8" stroke-width="1"/>
      <rect x="45" y="301" width="6" height="8" rx="2" fill="#e5e2e0" stroke="#cfcbc8" stroke-width="1"/>

      <!-- Document header badge pill -->
      <rect x="65" y="50" width="73" height="11" rx="3" fill="#f0efee" stroke="#d9d7d5" stroke-width="1"/>
      
      <!-- Header category tabs -->
      <rect x="66" y="70" width="41" height="14" rx="1.5" fill="#dedbd9" stroke="#e8e6e4" stroke-width="1"/>
      <rect x="114" y="70" width="41" height="14" rx="1.5" fill="#dedbd9" stroke="#e8e6e4" stroke-width="1"/>
      <rect x="163" y="70" width="41" height="14" rx="1.5" fill="#dedbd9" stroke="#e8e6e4" stroke-width="1"/>

      <!-- Title & Paragraph skeleton lines -->
      <rect x="66" y="104" width="215" height="3" fill="#a8a6a3"/>
      <rect x="66" y="121" width="215" height="1.4" fill="#d6d5d3"/>
      <rect x="66" y="138" width="215" height="1.4" fill="#d6d5d3"/>

      <!-- Field rows -->
      <rect x="66" y="160" width="23" height="5" rx="1" fill="#d6d3d2"/>
      <rect x="66" y="172" width="23" height="5" rx="1" fill="#d6d3d2"/>
      <rect x="95" y="161" width="56" height="1.4" fill="#d6d5d3"/>
      <rect x="95" y="173" width="56" height="1.4" fill="#d6d5d3"/>
      <rect x="95" y="184" width="56" height="1.4" fill="#d6d5d3"/>

      <rect x="66" y="193" width="23" height="5" rx="1" fill="#d6d3d2"/>
      <rect x="66" y="205" width="23" height="5" rx="1" fill="#d6d3d2"/>
      <rect x="95" y="194" width="56" height="1.4" fill="#d6d5d3"/>
      <rect x="95" y="206" width="56" height="1.4" fill="#d6d5d3"/>
      <rect x="95" y="218" width="56" height="1.4" fill="#d6d5d3"/>

      <!-- Section Graphic Frame (Light Blue Accent) -->
      <rect x="157" y="153" width="125" height="61" fill="none" stroke="#e2e1df" stroke-width="1"/>
      <rect x="163" y="159" width="113" height="49" fill="#dbe9fc"/>

      <!-- Blurry Text lines -->
      <g filter="url(#bl${uid})">
        <rect x="66" y="229" width="215" height="1.6" fill="#d6d5d3"/>
        <rect x="66" y="246" width="215" height="1.6" fill="#d6d5d3"/>
      </g>

      <rect x="66" y="263" width="44" height="1.4" fill="#d6d5d3"/>
      <rect x="236" y="263" width="45" height="1.4" fill="#d6d5d3"/>

      <!-- Bottom metadata labels -->
      <rect x="66" y="280" width="97" height="4" rx="1" fill="#d6d3d2"/>
      <rect x="66" y="291" width="97" height="4" rx="1" fill="#d6d3d2"/>
      <rect x="66" y="301" width="68" height="4" rx="1" fill="#d6d3d2"/>

      <!-- Signature verification block -->
      <rect x="194" y="280" width="98" height="26" fill="#ffffff" stroke="#e0dedc" stroke-width="1"/>
      <rect id="tan${uid}" x="197" y="283" width="92" height="20" fill="#feeecf" opacity="0"/>
      
      <!-- Cursive Signature "Dean M" -->
      <text x="210" y="297" font-family="'Brush Script MT', 'Caveat', cursive, sans-serif" font-size="15" font-style="italic" fill="#a48c6f" text-anchor="start">Dean M</text>
      <path d="M205 297c4-8 8-9 9-3s-5 5 4 2c6-2 9-4 11 0s5 1 7-1m8-10c2 6 2 12 4 12s3-9 5-12c2 8 4 12 7 6m6-2c3-4 6 0 10-3M200 303c4 3 12 1 14-2" fill="none" stroke="#ad9c84" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>

      <!-- Review inspection dashed boxes -->
      <rect id="m1${uid}" x="60" y="221" width="226" height="34" rx="2" fill="rgba(120,113,108,.05)" stroke="#78716c" stroke-width="1.2" stroke-dasharray="4 3" opacity="0"/>
      <rect id="m2${uid}" x="114" y="255" width="118" height="17" rx="2" fill="rgba(120,113,108,.05)" stroke="#78716c" stroke-width="1.2" stroke-dasharray="4 3" opacity="0"/>
    </g>`;

    /* Magnifier Lens Group (translated smoothly across document) */
    s += `<g id="lens${uid}">
      <!-- Soft drop shadow beneath lens -->
      <circle cx="3" cy="7" r="70" fill="#78716c" opacity="0.16" filter="url(#sb${uid})"/>
      
      <!-- Magnifier Handle -->
      <path id="ho${uid}" d="" fill="none" stroke="#a1a19f" stroke-width="16" stroke-linecap="round"/>
      <path id="hi${uid}" d="" fill="none" stroke="#d6d3d2" stroke-width="13" stroke-linecap="round"/>
      
      <!-- Beveled Outer Rim (Hollow ring with inner/outer stroke) -->
      <circle r="68" fill="#f8fafc" stroke="#a1a19f" stroke-width="2"/>
      
      <!-- Magnified Optics Layer clipped to circle r=62 -->
      <g clip-path="url(#lc${uid})">
        <!-- Transparent lens base backing (matches paper white so doc lines pop cleanly) -->
        <circle r="62" fill="#ffffff" opacity="0.95"/>
        
        <!-- Scaled real-time cloned document content -->
        <g id="mg${uid}">
          <use href="#doc${uid}" xlink:href="#doc${uid}"/>
        </g>
        
        <!-- Premium glass tint gradient overlay (subtle refraction gloss) -->
        <circle r="62" fill="url(#gt${uid})" style="mix-blend-mode: multiply; pointer-events: none;"/>
      </g>
      
      <!-- Inner lens rim edge -->
      <circle r="62" fill="none" stroke="#b9b6b3" stroke-width="1.3"/>
      
      <!-- Specular White Arc Highlight (top-left gloss) -->
      <path d="M-44 -30A53 53 0 0 1 -14 -50" fill="none" stroke="#ffffff" stroke-width="3.2" stroke-linecap="round" opacity="0.95"/>
    </g>`;

    /* Side Forensic Callout Cards */
    function calloutBox(x: number, y: number, w: number, h: number, isMute: boolean, isCs: boolean, inner: string) {
      const crFill = isMute ? "#f5f5f4" : "#ffffff";
      const crStroke = isMute ? "#d0cdca" : "#8d8a87";
      const cbFill = isMute ? "#d6d3d1" : "#8d8a87";
      return `<g class="co" data-x="${x}" data-y="${y}" opacity="0">
        <rect x="1.5" y="2.5" width="${w}" height="${h}" rx="2" fill="${cbFill}"/>
        <rect x="0" y="0" width="${w}" height="${h}" rx="2" fill="${crFill}" stroke="${crStroke}" stroke-width="1.2"/>
        ${inner}
      </g>`;
    }

    s += calloutBox(
      355,
      73,
      wB,
      28,
      false,
      false,
      `<text x="${wB / 2}" y="18.5" fill="#57534e" font-family="${F}" font-size="13" font-weight="500" text-anchor="middle">${TX.blurry}</text>`
    );

    s += calloutBox(
      372,
      143,
      wR,
      25,
      true,
      false,
      `<text x="${wR / 2}" y="16.5" fill="#a8a29e" font-family="${F}" font-size="13" font-weight="500" text-anchor="middle">${TX.review}</text>`
    );

    s += calloutBox(
      xC,
      166,
      wC,
      88,
      false,
      false,
      `<text x="${wC / 2}" y="27" fill="#3b3835" font-family="${F}" font-size="14" font-weight="700" text-anchor="middle">${TX.title}</text>
       <path d="M0 43H${wC}" stroke="#dedad7" stroke-width="1.2"/>
       <text x="${(wC * 0.3).toFixed(1)}" y="73" fill="#44403c" font-family="${F}" font-size="14" font-weight="700" text-anchor="middle">${TX.label}</text>
       <text id="sv${uid}" x="${(wC * 0.65).toFixed(1)}" y="73" fill="#f9bf04" font-family="${F}" font-size="15" font-weight="800" text-anchor="middle">${SCORE}/${OUT}</text>`
    );

    s += calloutBox(
      385,
      275,
      wM,
      39,
      false,
      true,
      `<text x="${wM / 2}" y="24" fill="#44403c" font-family="${F}" font-size="13" font-weight="700" text-anchor="middle">${TX.missing}</text>`
    );

    s += `</svg>`;

    root.innerHTML = `
      <div style="position:relative;width:100%;max-width:640px;aspect-ratio:585/357;margin:0 auto;color-scheme:light;font-family:${F};">
        ${s}
      </div>
    `;

    const q = (k: string) => root.querySelector(`#${k}${uid}`) as SVGElement | null;
    const cos = root.querySelectorAll(".co") as NodeListOf<SVGGElement>;
    const sv = q("sv");
    const tan = q("tan");
    const m1 = q("m1");
    const m2 = q("m2");
    const lens = q("lens");
    const mg = q("mg");
    const ho = q("ho");
    const hi = q("hi");

    if (!lens || !mg || !ho || !hi || !m1 || !m2 || !tan || !sv) return;

    const DX = 0.74, DY = 0.67;
    const hd = `M${(DX * 66).toFixed(1)} ${(DY * 66).toFixed(1)}L${(DX * 126).toFixed(1)} ${(DY * 126).toFixed(1)}`;
    ho.setAttribute("d", hd);
    hi.setAttribute("d", hd);

    const wp: [number, number, number][] = [
      [112, 92, 0],
      [215, 120, 2],
      [150, 226, 3.8],
      [150, 226, 4.4],
      [175, 270, 5.4],
      [175, 270, 5.9],
      [268, 265, 7.2],
      [268, 265, 11.6],
      [112, 92, 13],
    ];

    function lensAt(time: number): [number, number] {
      for (let i = 0; i < wp.length - 1; i++) {
        const a = wp[i], b = wp[i + 1];
        if (time <= b[2]) {
          const e = b[2] === a[2] ? 1 : ease((time - a[2]) / (b[2] - a[2]));
          return [lerp(a[0], b[0], e), lerp(a[1], b[1], e)];
        }
      }
      return [wp[0][0], wp[0][1]];
    }

    function show(el: Element | null, p: number, mul: number) {
      if (!el) return;
      const e = ease(p) * mul;
      el.setAttribute("opacity", e.toFixed(3));
      const ox = el.getAttribute("data-x") || "0";
      const oy = el.getAttribute("data-y") || "0";
      el.setAttribute("transform", `translate(${ox} ${(+oy + (1 - e) * 8).toFixed(1)})`);
    }

    let lastV = "";
    function render(time: number) {
      const fo = ease((time - 11.6) / 0.8);
      const p = lensAt(time);
      const lx = p[0];
      const ly = p[1] + Math.sin(time * 2.2) * 1.5;

      lens?.setAttribute("transform", `translate(${lx.toFixed(1)} ${ly.toFixed(1)})`);
      mg?.setAttribute("transform", `scale(${MAG}) translate(${(-lx).toFixed(1)} ${(-ly).toFixed(1)})`);
      m1?.setAttribute("opacity", (ease((time - 3.5) / 0.4) * (1 - fo)).toFixed(3));
      m2?.setAttribute("opacity", (ease((time - 5.1) / 0.4) * (1 - fo)).toFixed(3));
      tan?.setAttribute("opacity", (ease((time - 7.2) / 0.5) * (1 - fo)).toFixed(3));

      show(cos[1], (time - 0.9) / 0.4, 1 - fo);
      show(cos[0], (time - 3) / 0.4, 1 - fo);
      show(cos[3], (time - 4.9) / 0.4, 1 - fo);
      show(cos[2], (time - 7.4) / 0.4, 1 - fo);

      const v = SCORE + "/" + OUT;
      if (v !== lastV) {
        lastV = v;
        if (sv) sv.textContent = v;
      }
    }

    let raf = 0;
    let t0 = 0;
    let running = false;
    let io: IntersectionObserver | null = null;

    function frame(ms: number) {
      if (!t0) t0 = ms;
      const elapsed = ((ms - t0) / 1000) * speed;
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

    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      render(9.5);
    } else if ("IntersectionObserver" in window) {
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
  }, [score, outOf, loop, speed]);

  return <div ref={containerRef} className="w-full flex items-center justify-center" />;
}
