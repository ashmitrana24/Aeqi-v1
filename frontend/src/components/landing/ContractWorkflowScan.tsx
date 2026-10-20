"use client";

import React, { useEffect, useRef, useId } from "react";

export interface ContractWorkflowScanProps {
  loop?: number;
  className?: string;
}

export function ContractWorkflowScan({
  loop = 9,
  className = "",
}: ContractWorkflowScanProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const uniqueReactId = useId().replace(/:/g, "");

  useEffect(() => {
    const root = containerRef.current;
    if (!root) return;

    const R = (v: number) => Math.round(v * 100) / 100;
    const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
    const smooth = (u: number) => u * u * (3 - 2 * u);
    const easeOut = (u: number) => 1 - Math.pow(1 - u, 3);
    const seg = (t: number, a: number, b: number) => clamp((t - a) / (b - a));
    const segR = (t: number, r: [number, number]) =>
      clamp((t - r[0]) / (r[1] - r[0]));

    /* ── layout ───────────────────────────────────────────────────────────── */
    const VW = 700,
      VH = 380;
    const SP = { x: 30, y: 112, w: 296, h: 240 }; // splitter node
    const E1 = { x: 394, y: 20, w: 232, h: 132 }; // first extraction node
    const E2 = { x: 414, y: 196, w: 232, h: 132 }; // second extraction node
    const ROW = [
      { k: "If", tag: "other" },
      { k: "Else if", tag: "contract" },
      { k: "Else if", tag: "amendment" },
    ];
    const RY = [66, 110, 154]; // row tops inside splitter
    const RH = 36;
    const PATHS = [
      `M${SP.x + SP.w} ${SP.y + RY[1] + RH / 2}C362 ${
        SP.y + RY[1] + RH / 2
      } 358 ${E1.y + 74} ${E1.x} ${E1.y + 74}`,
      `M${SP.x + SP.w} ${SP.y + RY[2] + RH / 2}C368 ${
        SP.y + RY[2] + RH / 2
      } 372 ${E2.y + 68} ${E2.x} ${E2.y + 68}`,
    ];
    const ENDS = [
      [E1.x, E1.y + 74],
      [E2.x, E2.y + 68],
    ];
    const STARTS = [
      [SP.x + SP.w, SP.y + RY[1] + RH / 2],
      [SP.x + SP.w, SP.y + RY[2] + RH / 2],
    ];
    const TOTAL = loop || 9;

    /* timeline */
    const T: Record<string, [number, number]> = {
      hl1: [0.6, 1.0],
      arrow1: [0.9, 1.9],
      ext1: [1.8, 2.5],
      hl2: [3.2, 3.6],
      arrow2: [3.5, 4.5],
      ext2: [4.4, 5.1],
      out: [7.8, 8.4],
    };

    const id = uniqueReactId;

    /* ── pieces ───────────────────────────────────────────────────────────── */
    const tagW = (s: string, fs = 11.5) => R(s.length * fs * 0.6 + 16);
    const tag = (x: number, y: number, s: string, kind: string) => {
      const w = tagW(s);
      return `<g class="tag ${kind}"><rect x="${x}" y="${y}" width="${w}" height="22" rx="3"/><text x="${R(
        x + w / 2
      )}" y="${y + 15}" text-anchor="middle">${s}</text></g>`;
    };
    const aeqiLogo = (x: number, y: number) =>
      `<svg class="ico" x="${x}" y="${y}" width="15" height="13" viewBox="290 305 444 378" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M511.5 331.5L707 439L511.5 555.5L316 439Z" stroke="var(--ink)" stroke-width="42" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M316 538L511.5 655L707 538" stroke="var(--ink)" stroke-width="42" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>`;
    const dots = (x: number, y: number) =>
      [0, 6, 12]
        .map((i) => `<circle class="dt" cx="${x + i}" cy="${y}" r="1.4"/>`)
        .join("");
    const button = (x: number, y: number) =>
      `<g><rect class="btn" x="${x}" y="${y}" width="80" height="23" rx="2"/><text class="bt" x="${
        x + 8
      }" y="${y + 15.4}">Configure</text>
        <path class="bar" d="M${x + 65} ${
        y + 11.5
      }h9m-3.6-3.6l3.6 3.6-3.6 3.6" fill="none"/></g>`;
    const shell = (
      n: { x: number; y: number; w: number; h: number },
      inner: string
    ) =>
      `<rect class="sh" x="${n.x + 3}" y="${n.y + 3}" width="${n.w}" height="${
        n.h
      }" rx="2"/><rect class="cd" x="${n.x}" y="${n.y}" width="${n.w}" height="${
        n.h
      }" rx="2"/>${inner}`;

    const splitter = () => {
      const n = SP;
      const rows = ROW.map((r, i) => {
        const y = n.y + RY[i],
          tw = tagW(r.tag);
        return `<g><rect class="row" x="${n.x + 15}" y="${y}" width="${
          n.w - 30
        }" height="${RH}" rx="2"/>
          <rect data-hl="${i}" class="hl" x="${n.x + 15}" y="${y}" width="${
          n.w - 30
        }" height="${RH}" rx="2" opacity="0"/>
          <text class="rt" x="${n.x + 27}" y="${y + 22}">${r.k}</text>${tag(
          n.x + n.w - 29 - tw,
          y + 7,
          r.tag,
          "or"
        )}</g>`;
      }).join("");
      return shell(
        n,
        `<text class="ti" x="${n.x + 15}" y="${
          n.y + 22
        }">Doc splitter</text>${aeqiLogo(n.x + n.w - 30, n.y + 13)}${tag(
          n.x + 15,
          n.y + 32,
          "Split",
          "bl"
        )}${rows}
        <path class="dv" d="M${n.x} ${n.y + 202}H${n.x + n.w}"/>${dots(
          n.x + 17,
          n.y + 221
        )}${button(n.x + n.w - 95, n.y + 209)}`
      );
    };

    const extraction = (
      n: { x: number; y: number; w: number; h: number },
      title: string,
      what: string
    ) =>
      shell(
        n,
        `<text class="ti" x="${n.x + 15}" y="${
          n.y + 22
        }">${title}</text>${aeqiLogo(n.x + n.w - 30, n.y + 13)}${tag(
          n.x + 15,
          n.y + 32,
          "Extraction",
          "bl"
        )}
        <text class="rt" x="${n.x + 15}" y="${
          n.y + 76
        }">${what} extractor - <tspan class="lk">View processor →</tspan></text>
        <path class="dv" d="M${n.x} ${n.y + 88}H${n.x + n.w}"/>${dots(
          n.x + 17,
          n.y + 110
        )}${button(n.x + n.w - 95, n.y + 98)}`
      );

    const u = (s: string) => `${id}-${s}`;
    const defs = `<defs>
      ${[0, 1]
        .map(
          (i) =>
            `<mask id="${u(
              "m" + i
            )}" maskUnits="userSpaceOnUse" x="-50" y="-50" width="900" height="500"><path data-mask="${i}" d="${
              PATHS[i]
            }" fill="none" stroke="#fff" stroke-width="10" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1"/></mask>`
        )
        .join("")}
    </defs>`;

    const connMarkup = PATHS.map(
      (d, i) =>
        `<g data-conn="${i}" opacity="0"><g mask="url(#${u(
          "m" + i
        )})"><path data-flow="${i}" class="cn" d="${d}"/></g>
      <circle data-start="${i}" class="cs" cx="${STARTS[i][0]}" cy="${
          STARTS[i][1]
        }" r="2.6" opacity="0"/>
      <path data-head="${i}" class="ch" d="M-4.2 -4.2L0 0L-4.2 4.2" transform="translate(${
          ENDS[i][0]
        } ${ENDS[i][1]})" opacity="0"/></g>`
    ).join("");

    const markup = `${defs}<g>
      <g>${splitter()}</g>${connMarkup}
      <g data-node="0" opacity="0">${extraction(E1, "Extraction 1", "clause")}</g>
      <g data-node="1" opacity="0">${extraction(
        E2,
        "Extraction 2",
        "rider"
      )}</g></g>`;

    const styles = `
      .wf-${id} {
        display: block;
        width: 100%;
        height: 100%;
        --card: #fff;
        --edge: #d3d0ca;
        --shadow: #a9a6a3;
        --row: #f5f5f4;
        --ink: #57534e;
        --mute: #78716c;
        --orange: #ea580c;
        --orange-bg: #fff7ed;
        --orange-edge: #fed7aa;
        --blue: #2563eb;
        --blue-bg: #eff6ff;
        --blue-edge: #bfdbfe;
        --line: #78716c;
        font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
      }
      .wf-${id} .sh { fill: var(--shadow); }
      .wf-${id} .cd { fill: var(--card); stroke: var(--edge); stroke-width: 1.2; }
      .wf-${id} .ti { font-size: 11.5px; font-weight: 500; fill: var(--ink); }
      .wf-${id} .rt { font-size: 11.5px; fill: var(--ink); }
      .wf-${id} .lk { text-decoration: underline; fill: #292524; }
      .wf-${id} .ico { stroke: var(--ink); }
      .wf-${id} .ico path { stroke: var(--ink); fill: none; }
      .wf-${id} .row { fill: var(--row); }
      .wf-${id} .hl { fill: #fff7ed; stroke: #fb923c; stroke-width: 1.2; }
      .wf-${id} .tag text { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 11.5px; font-weight: 600; }
      .wf-${id} .tag.or rect { fill: var(--orange-bg); stroke: var(--orange-edge); stroke-width: 1; }
      .wf-${id} .tag.or text { fill: var(--orange); }
      .wf-${id} .tag.bl rect { fill: var(--blue-bg); stroke: var(--blue-edge); stroke-width: 1; }
      .wf-${id} .tag.bl text { fill: var(--blue); }
      .wf-${id} .dv { stroke: #e7e5e4; stroke-width: 1; }
      .wf-${id} .dt { fill: #78716c; }
      .wf-${id} .btn { fill: #fff; stroke: #d6d3d1; }
      .wf-${id} .bt { font-size: 11px; fill: var(--ink); }
      .wf-${id} .bar { stroke: var(--ink); stroke-width: 1.2; stroke-linecap: round; stroke-linejoin: round; }
      .wf-${id} .cn { fill: none; stroke: var(--line); stroke-width: 1.7; stroke-linecap: round; stroke-dasharray: .1 5; }
      .wf-${id} .cs { fill: var(--line); }
      .wf-${id} .ch { fill: none; stroke: var(--line); stroke-width: 1.5; stroke-linecap: round; stroke-linejoin: round; }
    `;

    root.innerHTML = `
      <style>${styles}</style>
      <svg class="wf-${id}" viewBox="0 0 ${VW} ${VH}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="A document splitter routes contracts to a clause extraction node, then amendments to a rider extraction node, with dotted arrows tracing out between them.">
        ${markup}
      </svg>
    `;

    const svg = root.querySelector(`svg.wf-${id}`);
    if (!svg) return;

    const $ = (s: string) => svg.querySelector(s);
    const set = (el: Element | null, k: string, v: number | string) => {
      if (!el) return;
      el.setAttribute(k, typeof v === "number" ? R(v).toString() : v);
    };

    const hl = [1, 2].map((i) => $(`[data-hl="${i}"]`));
    const mask = [0, 1].map((i) => $(`[data-mask="${i}"]`));
    const conn = [0, 1].map((i) => $(`[data-conn="${i}"]`));
    const flow = [0, 1].map((i) => $(`[data-flow="${i}"]`));
    const start = [0, 1].map((i) => $(`[data-start="${i}"]`));
    const head = [0, 1].map((i) => $(`[data-head="${i}"]`));
    const node = [0, 1].map((i) => $(`[data-node="${i}"]`));
    const ARR: [number, number][] = [T.arrow1, T.arrow2],
      EXT: [number, number][] = [T.ext1, T.ext2],
      HL: [number, number][] = [T.hl1, T.hl2];

    function frame(t: number) {
      const out = 1 - smooth(segR(t, T.out));
      [0, 1].forEach((i) => {
        /* the branch lights up, then the dotted arrow traces out, then the node arrives */
        const h =
          smooth(segR(t, HL[i])) *
          (1 - smooth(seg(t, ARR[i][1], ARR[i][1] + 0.5)));
        if (hl[i]) set(hl[i], "opacity", h);
        const a = segR(t, ARR[i]),
          da = smooth(a);
        set(mask[i], "stroke-dashoffset", 1 - da);
        set(conn[i], "opacity", (a > 0 ? 1 : 0) * out);
        set(start[i], "opacity", smooth(seg(t, ARR[i][0], ARR[i][0] + 0.25)));
        set(head[i], "opacity", smooth(seg(t, ARR[i][1] - 0.25, ARR[i][1])));
        set(flow[i], "stroke-dashoffset", -(t / TOTAL) * 5.1 * 6);
        const e = easeOut(segR(t, EXT[i]));
        set(node[i], "opacity", e * out);
        set(node[i], "transform", `translate(${R(8 * (1 - e))} 0)`);
      });
    }

    let raf = 0,
      t0 = 0,
      running = false,
      io: IntersectionObserver | null = null;
    const frozen = false;

    const tick = (now: number) => {
      if (!running) return;
      const t = ((now - t0) / 1000) % TOTAL;
      frame(t);
      raf = requestAnimationFrame(tick);
    };

    const run = () => {
      if (running) return;
      running = true;
      t0 = performance.now();
      raf = requestAnimationFrame(tick);
    };

    const stop = () => {
      running = false;
      cancelAnimationFrame(raf);
    };

    const still =
      typeof window !== "undefined" &&
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    frame(still ? 8 : 0);
    if (!still) {
      if (typeof window !== "undefined" && "IntersectionObserver" in window) {
        io = new IntersectionObserver((entries) => {
          if (entries[0].isIntersecting) {
            if (!frozen) run();
          } else {
            stop();
          }
        });
        io.observe(root);
      } else {
        run();
      }
    }

    return () => {
      stop();
      io?.disconnect();
      root.innerHTML = "";
    };
  }, [loop, uniqueReactId]);

  return <div ref={containerRef} className={`relative w-full h-full flex items-center justify-center ${className}`} />;
}
