"use client";

import React, { useEffect, useRef, useId } from "react";

export interface ComposerTraceProps {
  loop?: number;
  title?: string;
  accuracy?: number;
  className?: string;
  onComplete?: () => void;
}

export function ComposerTraceScan({
  loop = 30,
  title = "Composer Agent Trace",
  accuracy = 85.54,
  className = "",
  onComplete,
}: ComposerTraceProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const onCompleteRef = useRef(onComplete);

  useEffect(() => {
    onCompleteRef.current = onComplete;
  }, [onComplete]);

  const uniqueReactId = useId().replace(/:/g, "");

  useEffect(() => {
    const root = containerRef.current;
    if (!root) return;

    const F = 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';
    const M = 'ui-monospace, Menlo, Consolas, monospace';
    const T = loop || 30;
    const TITLE = title || "Composer Agent Trace";
    const ACC = accuracy ?? 85.54;
    const id = uniqueReactId;

    const styles = `
      .ct-${id} {
        position: relative;
        width: 100%;
        height: 100%;
        min-height: 460px;
        color-scheme: light;
        font-family: ${F};
      }
      .ct-${id} svg {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        overflow: hidden;
      }
      .ct-${id} .cde { fill: #a9a6a3; }
      .ct-${id} .cd { fill: #fff; stroke: #b5b5b5; stroke-width: 1.2; }
      .ct-${id} .rw { fill: #fafaf9; stroke: #eeedec; stroke-width: 1; }
      .ct-${id} .pb { fill: #f0efee; }
      .ct-${id} .db { fill: #e9e8e6; }
      .ct-${id} .chipe { fill: #a9a6a3; }
      .ct-${id} .chip { fill: #fff; stroke: #b5b5b5; stroke-width: 1.2; }
      .ct-${id} .chl { fill: #787572; font: 400 12px ${F}; }
      .ct-${id} .pn { fill: #fff; stroke: #b5b5b5; stroke-width: 1.2; }
      .ct-${id} .pe { fill: #a9a6a3; }
      .ct-${id} .tt { fill: #7a7876; font: 400 15px ${F}; }
      .ct-${id} .plb { fill: #f4f8fe; stroke: #dfe8f5; stroke-width: 1; }
      .ct-${id} .ph { fill: #515355; font: 500 12.5px ${F}; }
      .ct-${id} .pl { fill: #888a8b; font: 400 12px ${F}; }
      .ct-${id} .pi { fill: #727476; font: 400 12px ${F}; }
      .ct-${id} .gb { fill: #f1f1ef; }
      .ct-${id} .sk { fill: #e8e7e5; opacity: .7; }
      .ct-${id} .th { fill: #6e6e6c; font: 400 13.5px ${F}; }
      .ct-${id} .eb { fill: #f0fbf5; stroke: #cdf3de; stroke-width: 1; }
      .ct-${id} .eh { fill: #919b94; font: 400 12.5px ${F}; }
      .ct-${id} .al { fill: #a8b4ad; font: 400 13px ${F}; }
      .ct-${id} .av { fill: #666863; font: 700 13px ${M}; }
      .ct-${id} .ob { fill: #fbf1e4; stroke: #f1dcb8; stroke-width: 1; }
      .ct-${id} .tb { fill: #f9fcfb; stroke: #b5f0f2; stroke-width: 1; }
      .ct-${id} .cc { fill: #756f66; font: 400 10px ${M}; }
      .ct-${id} .ko { fill: #e98d24; font: 400 10px ${M}; }
      .ct-${id} .kt { fill: #2a9b9e; font: 400 10px ${M}; }
    `;

    interface LineDef {
      cid: string;
      t0: number;
      dur: number;
      W: number;
      el?: SVGRectElement | null;
    }

    const lines: LineDef[] = [];
    const clamp = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
    const ease = (v: number) => {
      v = clamp(v);
      return v < 0.5 ? 4 * v * v * v : 1 - Math.pow(-2 * v + 2, 3) / 2;
    };
    const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

    const rc = (
      c: string,
      x: number,
      y: number,
      w: number,
      h: number,
      r?: number,
      extra?: string
    ) =>
      `<rect class="${c}" x="${x}" y="${y}" width="${w}" height="${h}"${
        r ? ` rx="${r}"` : ""
      }${extra || ""}/>`;

    function ln(
      txt: string,
      x: number,
      y: number,
      W: number,
      cls: string,
      t0: number,
      dur: number
    ) {
      const cid = `cl${id}_${lines.length}`;
      lines.push({ cid, t0, dur, W });
      return `<clipPath id="${cid}"><rect x="${x}" y="${
        y - 15
      }" width="0" height="22"/></clipPath><text class="${cls}" x="${x}" y="${y}" textLength="${W}" lengthAdjust="spacingAndGlyphs" clip-path="url(#${cid})">${txt}</text>`;
    }

    const sw = (t: string) => Math.round(t.length * 5.8);
    const mw = (t: string) => Math.round(t.length * 6.0);

    function card(x: number, y: number, w: number, h: number) {
      // 1. Solid shadow underlay offset by 3px with subtle Gaussian drop shadow onto grid
      let s = rc("cde", x, y + 3, w, h, 2, ` filter="url(#cardShadow${id})"`);
      // 2. White card surface with clean, crisp 1.2px outline matching screenshot
      s += rc("cd", x, y, w, h, 2);
      [22, 40, 58, 76, 94].forEach((d) => {
        s += `<circle cx="${x + 13}" cy="${y + d}" r="2.8" fill="#e8e6e4" stroke="#d5d3d0" stroke-width="0.75"/>`;
      });
      s +=
        rc("rw", x + 38, y + 32, w - 52, 14, 2) +
        rc("rw", x + 38, y + 52, w - 52, 14, 2);
      s +=
        rc("pb", x + w - 120, y + 108, 72, 13, 2) +
        rc("pb", x + w - 42, y + 108, 34, 13, 2) +
        rc("pb", x + w - 138, y + 128, 130, 5, 2.5);
      s +=
        rc("db", x + w - 120, y + 90, 112, 1.2) +
        rc("db", x + w - 120, y + 99, 112, 1.2);
      if (h > 240) {
        s +=
          rc("rw", x + 20, y + h - 90, w - 36, 15, 2) +
          rc("rw", x + 20, y + h - 68, w - 36, 15, 2);
      }
      return s;
    }

    function chip(x: number, y: number, t: string) {
      const cw = 110;
      return (
        rc("chipe", x, y + 2.5, cw, 25, 2, ` filter="url(#cardShadow${id})"`) +
        rc("chip", x, y, cw, 25, 2) +
        `<text class="chl" x="${x + cw / 2}" y="${
          y + 16.5
        }" text-anchor="middle">${t}</text>`
      );
    }

    // Step distance between documents in the single column on the right
    const STEP = 370;
    const CARD_W = 290;
    const CARD_H = 350;
    const COL_X = 420;

    // Single vertical column of document cards sliding top to down without any top/bottom gaps
    const slidingColumn = `
      <!-- Card -3 -->
      <g>
        ${card(COL_X, -1040, CARD_W, CARD_H)}
        ${chip(COL_X + 165, -1018, "Thought for 6s...")}
      </g>
      <!-- Card -2 -->
      <g>
        ${card(COL_X, -670, CARD_W, CARD_H)}
        ${chip(COL_X + 165, -648, "Thought for 5s...")}
      </g>
      <!-- Card -1: Extends across top border (y = 0) -->
      <g>
        ${card(COL_X, -300, CARD_W, CARD_H)}
        ${chip(COL_X + 165, -278, "Thought for 4s...")}
      </g>
      <!-- Card 0: Positioned for Slide 1 (Plan) -->
      <g>
        ${card(COL_X, 70, CARD_W, CARD_H)}
        ${chip(COL_X + 165, 92, "Thought for 5s...")}
      </g>
      <!-- Card 1: Extends across bottom border (y = 480) -->
      <g>
        ${card(COL_X, 440, CARD_W, CARD_H)}
        ${chip(COL_X + 165, 462, "Thought for 7s...")}
      </g>
      <!-- Card 2: Wrap buffer -->
      <g>
        ${card(COL_X, 810, CARD_W, CARD_H)}
        ${chip(COL_X + 165, 832, "Thought for 6s...")}
      </g>
      <!-- Card 3: Wrap buffer -->
      <g>
        ${card(COL_X, 1180, CARD_W, CARD_H)}
        ${chip(COL_X + 165, 1202, "Thought for 5s...")}
      </g>
    `;

    // Bottom-left document card matching screenshot
    const bottomLeftDoc = `
      ${card(15, 360, 290, 200)}
      ${chip(14, 348, "Thought for 3s...")}
    `;

    const s = `
      <style>${styles}</style>
      <svg viewBox="0 0 740 480" preserveAspectRatio="xMidYMid slice" role="presentation">
        <defs>
          <filter id="cardShadow${id}" x="-10%" y="-10%" width="120%" height="130%">
            <feDropShadow dx="0" dy="3.5" stdDeviation="2.5" flood-color="#1c1917" flood-opacity="0.12"/>
          </filter>
          <clipPath id="pc${id}">
            <rect id="pcr${id}" x="0" y="0" width="440" height="282"/>
          </clipPath>
          <clipPath id="gc${id}">
            <rect x="16" y="54" width="408" height="58"/>
          </clipPath>
          <linearGradient id="sg${id}">
            <stop offset="0" stop-color="#fff" stop-opacity="0"/>
            <stop offset=".5" stop-color="#fff" stop-opacity=".9"/>
            <stop offset="1" stop-color="#fff" stop-opacity="0"/>
          </linearGradient>
        </defs>

        <!-- Static bottom-left doc matching screenshot -->
        <g opacity="0.95">
          ${bottomLeftDoc}
        </g>

        <!-- Single column of docs sliding from top to down (solid opacity, no fade in/out) -->
        <g id="colSlide${id}" opacity="0.95">
          ${slidingColumn}
        </g>

        <!-- Foreground: Composer Agent Trace Card -->
        <g id="pn${id}" transform="translate(130 95)">
          ${rc("pe", 0, 3, 440, 282, 0, ` id="pe${id}" filter="url(#cardShadow${id})"`)}
          ${rc("pn", 0, 0, 440, 282, 0, ` id="pb${id}"`)}
          <text class="tt" x="18" y="34">${TITLE}</text>

          <!-- Top-right skeleton indicator bars -->
          ${rc("sk", 290, 24, 46, 5, 2.5)}
          ${rc("sk", 344, 24, 32, 5, 2.5)}
          ${rc("sk", 384, 24, 38, 5, 2.5)}

          <g clip-path="url(#pc${id})">
            <!-- state 1: plan -->
            <g id="s1${id}">
              ${rc("plb", 16, 54, 408, 212, 2)}
              ${ln("Composer Agent", 28, 80, 88, "ph", 1.0, 0.6)}
              ${ln("Plan", 28, 102, 24, "pl", 1.6, 0.5)}
              ${[
                "1. Run the full evaluation set to get accuracy.",
                "2. Identify the fields and run deep error analysis on them.",
                "3. Inspect surfaced examples to validate patterns.",
                "4. Propose concise schema updates and test them with eval runs.",
              ]
                .map((t, i) => ln(t, 34, 124 + i * 21, sw(t), "pi", 2.2 + i * 0.9, 0.8))
                .join("")}
              ${ln(
                "Executing step 1 now: running the full eval set with configurations.",
                28,
                222,
                sw("Executing step 1 now: running the full eval set with configurations."),
                "pi",
                5.8,
                1.3
              )}
            </g>

            <!-- state 2: evaluation -->
            <g id="s2a${id}">
              ${rc("gb", 16, 54, 408, 58, 2)}
              <g clip-path="url(#gc${id})">
                ${rc("sk", 28, 68, 140, 5, 2.5)}
                ${rc("sk", 28, 84, 100, 5, 2.5)}
                ${rc("sk", 28, 98, 120, 5, 2.5)}
                ${rc("sk", 280, 68, 120, 5, 2.5)}
                ${rc("sk", 310, 84, 90, 5, 2.5)}
                ${rc("sk", 290, 98, 110, 5, 2.5)}
                <rect id="sh${id}" x="-140" y="54" width="140" height="58" fill="url(#sg${id})"/>
              </g>
              <text class="th" x="220" y="88" text-anchor="middle">Thought for 3s</text>
            </g>
            <g id="s2b${id}">
              ${rc("eb", 16, 126, 408, 76, 2)}
              ${ln("Evaluation set run", 28, 153, 105, "eh", 12.4, 0.75)}
              ${ln("Accuracy", 28, 181, 52, "al", 13.3, 0.7)}
              <text class="av" id="av${id}" x="96" y="181" opacity="0">0.00%</text>
            </g>

            <!-- state 3: refined rule -->
            <g id="s3a${id}">
              ${rc("ob", 16, 54, 408, 70, 2)}
              ${ln('&quot;description&quot;:', 28, 74, 82, "ko", 20.8, 0.4)}
              ${ln(
                "\u201CThe agreed-upon date by which the property",
                116,
                74,
                mw("\u201CThe agreed-upon date by which the property"),
                "cc",
                21.25,
                0.55
              )}
              ${[
                "transaction must be completed and ownership transferred. May",
                "be labeled as \u2018Closing Date\u2019, \u2018Settlement Date\u2019, or similar\u201D",
              ]
                .map((t, i) =>
                  ln(t, 28, 88 + i * 14, mw(t), "cc", 21.85 + i * 0.6, 0.55)
                )
                .join("")}
            </g>
            <g id="s3b${id}">
              ${rc("tb", 16, 136, 408, 114, 2)}
              ${ln('&quot;description&quot;:', 28, 156, 82, "kt", 23.2, 0.35)}
              ${ln(
                "\u201CThe agreed closing/settlement date for the",
                116,
                156,
                mw("\u201CThe agreed closing/settlement date for the"),
                "cc",
                23.6,
                0.5
              )}
              ${[
                "transaction. Prefer the most recent agreed date: if an addendum or",
                "amendment revises the closing date, return the updated date from",
                "that addendum. Look for labels, such as \\&quot;Closing Date\\&quot;,",
                "\\&quot;Settlement Date\\&quot;, or \\&quot;Close of Escrow\\&quot;; if a range is given,",
                "return the specific date stated. Leave null if not specified.\u201D",
              ]
                .map((t, i) => {
                  const tw = t.replace(/&quot;/g, '"');
                  return ln(t, 28, 170 + i * 14, mw(tw), "cc", 24.15 + i * 0.55, 0.5);
                })
                .join("")}
            </g>
          </g>
        </g>
      </svg>
    `;

    root.className = `ct-${id} ${className}`;
    root.innerHTML = s;

    const q = (k: string) => root.querySelector(`#${k}${id}`);
    const colSlide = q("colSlide") as SVGGElement | null;
    const pcr = q("pcr") as SVGRectElement | null;
    const pe = q("pe") as SVGRectElement | null;
    const pb = q("pb") as SVGRectElement | null;
    const s1 = q("s1") as SVGGElement | null;
    const s2a = q("s2a") as SVGGElement | null;
    const s2b = q("s2b") as SVGGElement | null;
    const s3a = q("s3a") as SVGGElement | null;
    const s3b = q("s3b") as SVGGElement | null;
    const av = q("av") as SVGTextElement | null;
    const sh = q("sh") as SVGRectElement | null;

    lines.forEach((l) => {
      l.el = root.querySelector(`#${l.cid} rect`) as SVGRectElement | null;
    });

    const HP = 282,
      HE = 236,
      HR = 282;

    function hAt(t: number) {
      if (t < 9.5) return HP;
      if (t < 10.5) return lerp(HP, HE, ease((t - 9.5) / 1.0));
      if (t < 19.5) return HE;
      if (t < 20.5) return lerp(HE, HR, ease((t - 19.5) / 1.0));
      return HR;
    }

    // Step-wise slide calculations for the single column of documents:
    // With each slide, the next document moves down into place and locks during the animation.
    // Slides occur during the 1-second phase handoffs (9.5-10.5s, 19.5-20.5s, 29.5-0.5s).
    // Total distance per loop is 3 * STEP = 1110px.
    function getSlideOffset(time: number): number {
      const P = 10.0;
      const adjusted = (time + 0.5) % (3 * P);
      const k = Math.floor(adjusted / P);
      const tInPhase = adjusted - k * P;
      const slideDuration = 1.0;
      const slideU =
        tInPhase < slideDuration ? ease(tInPhase / slideDuration) : 1;
      const totalOffset = (k + slideU) * STEP;
      return totalOffset % (3 * STEP);
    }

    function render(time: number) {
      if (
        !colSlide ||
        !pcr ||
        !pe ||
        !pb ||
        !s1 ||
        !s2a ||
        !s2b ||
        !s3a ||
        !s3b ||
        !av ||
        !sh
      ) {
        return;
      }

      // 1. Documents slide continuously from top to down with each slide pausing for its animation
      const offsetY = getSlideOffset(time);
      colSlide.setAttribute("transform", `translate(0 ${offsetY.toFixed(1)})`);

      // 2. Trace panel height morphs to match the active phase
      const h = hAt(time);
      pcr.setAttribute("height", h.toString());
      pe.setAttribute("height", h.toString());
      pb.setAttribute("height", h.toString());

      // 3. Lines reveal wipe for the active state
      lines.forEach((l) => {
        l.el?.setAttribute(
          "width",
          (ease((time - l.t0) / l.dur) * (l.W + 4)).toFixed(1)
        );
      });

      // State 1: Plan (Active during Slide 1: time 0.0s -> 9.5s, resting pause until 9.5s, handoff to 10.2s)
      const s1Active =
        time < 9.5
          ? time < 0.5
            ? ease((time + 0.2) / 0.7)
            : 1
          : time < 10.2
          ? 1 - ease((time - 9.5) / 0.7)
          : time > 29.8
          ? ease((time - 29.8) / 0.7)
          : 0;
      s1.style.opacity = s1Active.toString();

      // State 2: Evaluation (Active during Slide 2: time 9.8s -> 20.2s, resting pause 16.6s -> 19.5s)
      const s2Active =
        time < 9.8
          ? 0
          : time < 10.5
          ? ease((time - 9.8) / 0.7)
          : time < 19.5
          ? 1
          : time < 20.2
          ? 1 - ease((time - 19.5) / 0.7)
          : 0;
      s2a.style.opacity = s2Active.toString();
      s2b.style.opacity = s2Active.toString();
      s2b.setAttribute(
        "transform",
        `translate(0 ${((1 - s2Active) * 4).toFixed(1)})`
      );

      // Shimmer sweep across the thought bars
      const shU = clamp((time - 10.8) / 1.8);
      sh.setAttribute("x", (-140 + 604 * shU).toFixed(1));
      sh.style.opacity = time >= 10.8 && time <= 12.6 ? "1" : "0";

      // Accuracy counter ticking up to 85.54%
      const cv = ease((time - 14.2) / 2.4);
      av.setAttribute("opacity", time >= 14.1 && time <= 20.0 ? "1" : "0");
      av.textContent = `${(ACC * cv).toFixed(2)}%`;

      // State 3: Refined rule (Active during Slide 3: time 19.8s -> 30.0s, resting pause 27.9s -> 29.5s)
      const s3Active =
        time < 19.8
          ? 0
          : time < 20.5
          ? ease((time - 19.8) / 0.7)
          : time < 29.5
          ? 1
          : time < 30.2
          ? 1 - ease((time - 29.5) / 0.7)
          : 0;
      s3a.style.opacity = s3Active.toString();
      s3b.style.opacity = s3Active.toString();
    }

    let raf = 0;
    let t0 = 0;
    let running = false;
    let io: IntersectionObserver | null = null;
    let completedOnce = false;

    function frame(ms: number) {
      if (!t0) t0 = ms;
      const elapsed = (ms - t0) / 1000;
      if (elapsed >= T && !completedOnce) {
        completedOnce = true;
        onCompleteRef.current?.();
      }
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

    const still =
      typeof window !== "undefined" &&
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (still) {
      render(2.5);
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
      io?.disconnect();
      root.innerHTML = "";
    };
  }, [loop, title, accuracy, className, uniqueReactId]);

  return <div ref={containerRef} />;
}
