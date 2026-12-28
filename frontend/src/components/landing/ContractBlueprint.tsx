"use client";

import React, { useEffect, useRef, useState } from "react";

/**
 * A contract drawn like a circuit board: the page is the chip, and wires join the
 * parts that Aeqi compares. Each `Part` is one comparison and lights up as a whole.
 *
 * Built to stay light. Every position is fixed, so the server and the browser draw
 * the same thing, and rows of text are dashed lines instead of thousands of shapes.
 * The lines draw in once. Nothing runs before or after that.
 */

const WIDTH = 1120;
const HEIGHT = 400;
const PAGE = { left: 338, right: 782, top: 118 };

type Point = readonly [x: number, y: number];
type Phase = "drawn" | "waiting" | "drawing";

const round = (v: number) => Math.round(v * 10) / 10;
const box = (x: number, y: number, w: number, h: number) => `M${x} ${y}h${w}v${h}h${-w}z`;
const circle = (x: number, y: number, r: number) => `M${x - r} ${y}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0`;
const repeat = (count: number, draw: (index: number) => string) => Array.from({ length: count }, (_, i) => draw(i)).join("");

/** Parallel wires along one route, with corners that stay evenly spaced. */
function wires(route: readonly Point[], count: number, gap = 4): string {
  const normal = (a: Point, b: Point): Point => {
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    return [-(b[1] - a[1]) / length, (b[0] - a[0]) / length];
  };
  return repeat(count, (wire) => {
    const offset = (wire - (count - 1) / 2) * gap;
    return route
      .map((point, i) => {
        const before = normal(route[Math.max(0, i - 1)], route[Math.max(1, i)]);
        const after = normal(route[Math.min(route.length - 2, i)], route[Math.min(route.length - 1, i + 1)]);
        const mid: Point = [before[0] + after[0], before[1] + after[1]];
        const scale = (2 * offset) / (mid[0] ** 2 + mid[1] ** 2);
        return `${i ? "L" : "M"}${round(point[0] + mid[0] * scale)} ${round(point[1] + mid[1] * scale)}`;
      })
      .join("");
  });
}

/** A small chip with legs above and below. */
const chip = (x: number, y: number, w: number, h: number, legs: number) => {
  const step = w / legs;
  return (
    box(x, y, w, h) +
    box(x + 6, y + 6, w - 12, h - 12) +
    repeat(legs, (i) => `M${round(x + step * (i + 0.5))} ${y}v-6M${round(x + step * (i + 0.5))} ${y + h}v6`)
  );
};
const pads = (x: number, y: number, columns: number, rows: number, w = 7, h = 5, gapX = 4, gapY = 4) =>
  repeat(columns * rows, (i) => box(x + (i % columns) * (w + gapX), y + Math.floor(i / columns) * (h + gapY), w, h));
const vias = (x: number, y: number, count: number, gap = 4) =>
  repeat(count, (i) => circle(x, round(y + (i - (count - 1) / 2) * gap), 1.2));

/** Lines of text as word-length strokes. A fixed sequence stands in for chance. */
function textRows(left: number, right: number, top: number, bottom: number, skip: (row: number) => boolean) {
  let seed = 7;
  const next = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
  let path = "";
  for (let row = 0, y = top; y < bottom; row++, y += 7) {
    if (skip(row)) continue;
    const lastOfClause = skip(row + 1);
    const end = lastOfClause ? left + (right - left) * (0.35 + next() * 0.4) : right;
    for (let x = left; x < end - 10; ) {
      const word = Math.min(2 + Math.floor(next() * 7), Math.floor((end - x) / 6));
      path += `M${x} ${y}h${word * 6 - 2}`;
      x += word * 6 + 6;
    }
  }
  return path;
}

const TEXT = textRows(362, 758, 171, HEIGHT + 6, (row) => row % 8 === 7);
const FINGERPRINT = repeat(9, (row) =>
  repeat(16, (col) => ((row * 7 + col * 5 + ((row * col) % 3)) % 4 ? `M${876 + col * 12} ${318 + row * 10}h8` : "")),
);
const TABS = Array.from({ length: 7 }, (_, i) => 350 + i * 63);

const LINE =
  "group-data-[phase=waiting]/bp:[stroke-dasharray:2] group-data-[phase=waiting]/bp:[stroke-dashoffset:2] " +
  "group-data-[phase=drawing]/bp:[stroke-dasharray:2] group-data-[phase=drawing]/bp:[stroke-dashoffset:0] " +
  "group-data-[phase=drawing]/bp:transition-[stroke-dashoffset] group-data-[phase=drawing]/bp:duration-[1400ms] group-data-[phase=drawing]/bp:ease-out";
const FADE =
  "group-data-[phase=waiting]/bp:opacity-0 group-data-[phase=drawing]/bp:transition-opacity " +
  "group-data-[phase=drawing]/bp:duration-700 group-data-[phase=drawing]/bp:delay-700";

/** A path that can draw itself. `pathLength` gives each of its strokes a length of about 1. */
function Line({ d, soft }: { d: string; soft?: boolean }) {
  return <path d={d} pathLength={d.split("M").length - 1} opacity={soft ? 0.6 : undefined} className={LINE} />;
}

/** Words inside the drawing's boxes. */
function Label({ x, y, children }: { x: number; y: number; children: React.ReactNode }) {
  return (
    <text x={x} y={y} textAnchor="middle" fill="currentColor" stroke="none" className={`font-mono text-[9px] ${FADE}`}>
      {children}
    </text>
  );
}

/** Parts that belong together turn blue together. `areas` are the places that react to the mouse. */
function Part({ name, areas, children }: { name: string; areas: [number, number, number, number][]; children: React.ReactNode }) {
  return (
    <g data-part={name} className="text-stone-400 transition-colors duration-200 hover:text-blue-03">
      {areas.map(([x, y, width, height]) => (
        <rect key={`${x}-${y}`} x={x} y={y} width={width} height={height} fill="transparent" stroke="none" />
      ))}
      {children}
    </g>
  );
}

export function ContractBlueprint({ className = "" }: { className?: string }) {
  const ref = useRef<SVGSVGElement>(null);
  // Complete from the start, so nothing is missing without scripts or motion.
  const [phase, setPhase] = useState<Phase>("drawn");

  useEffect(() => {
    if (!ref.current || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let waiting = false;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) {
          waiting = true;
          setPhase("waiting");
          return;
        }
        observer.disconnect();
        if (!waiting) return;
        setPhase("drawing");
        timer = setTimeout(() => setPhase("drawn"), 1700);
      },
      { threshold: 0.25 },
    );
    observer.observe(ref.current);
    return () => {
      observer.disconnect();
      clearTimeout(timer);
    };
  }, []);

  return (
    <svg
      ref={ref}
      data-phase={phase}
      aria-hidden="true"
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      fill="none"
      stroke="currentColor"
      strokeWidth={0.9}
      className={`group/bp block text-stone-400 ${className}`}
    >
      {/* The page: edge, pins and printed lines */}
      <Line d={`M${PAGE.left} ${HEIGHT + 5}V${PAGE.top}H${PAGE.right}V${HEIGHT + 5}`} />
      <Line soft d={`M${PAGE.left + 8} ${HEIGHT + 5}V${PAGE.top + 8}H${PAGE.right - 8}V${HEIGHT + 5}`} />
      <Line d={repeat(12, (i) => box(PAGE.left - 14, 140 + i * 22, 20, 9) + box(PAGE.right - 6, 140 + i * 22, 20, 9))} />
      <Line soft d={repeat(12, (i) => box(PAGE.left - 20, 142 + i * 22, 6, 5) + box(PAGE.right + 14, 142 + i * 22, 6, 5))} />
      {/* Title between the two parties */}
      <Line d={box(470, 135, 180, 18) + box(476, 140, 168, 8) + box(362, 132, 62, 24) + box(696, 132, 62, 24) + `M424 144h46M650 144h46`} />
      <Line soft d={`M368 139h34M368 144h48M368 149h26M702 139h42M702 144h28M702 149h48`} />
      <g className={FADE}>
        {/* Hollow blocks: a dashed line with a thinner one in the background colour on top */}
        <path d={TEXT} strokeWidth={4} strokeDasharray="4 2" />
        <path d={TEXT} strokeWidth={2.4} strokeDasharray="2.4 3.6" strokeDashoffset={-0.8} className="stroke-stone-50" />
      </g>

      {/* Clause tabs along the top, each wired into the page */}
      {TABS.map((x, i) => {
        if (i === 0 || i === 6) return null;
        return (
          <Part key={x} name={`clause-${i + 1}`} areas={[[x, 38, 46, 80]]}>
            <Tab x={x} label={i + 1} />
          </Part>
        );
      })}

      {/* Start date against end date: the calendar and the clause on the term */}
      <Part name="dates" areas={[[TABS[0], 38, 46, 80], [1000, 44, 72, 66]]}>
        <Tab x={TABS[0]} label={1} />
        <Line d={wires([[373, 38], [373, 26], [387, 12], [1022, 12], [1036, 26], [1036, 44]], 3)} />
        <Line d={box(1000, 44, 72, 66) + `M1000 58h72` + repeat(5, (i) => `M${1012 + i * 12} 58v52`) + repeat(4, (i) => `M1000 ${68.4 + i * 10.4}h72`)} />
        <Line d={box(1014, 70, 8, 7) + box(1050, 91, 8, 7) + `M1022 73.5h14v21h14`} />
      </Part>

      {/* A reference against the clause it names */}
      <Part name="reference" areas={[[TABS[6], 38, 46, 80], [700, 214, 58, 14], [758, 118, 14, 110]]}>
        <Tab x={TABS[6]} label={7} />
        <rect x={698} y={214} width={52} height={13} className="fill-stone-50" />
        <Label x={724} y={224}>clause 7</Label>
        <Line d={wires([[750, 220.5], [758, 220.5], [766, 212.5], [766, 126], [758, 118]], 2, 3)} />
      </Part>

      {/* Amount in words against the amount in figures */}
      <Part name="amounts" areas={[[196, 244, 142, 78]]}>
        <Line d={box(196, 244, 72, 26) + box(200, 248, 64, 18) + box(196, 296, 72, 26) + box(200, 300, 64, 18)} />
        <Label x={232} y={260}>thirty</Label>
        <Label x={232} y={312}>30</Label>
        <Line d={wires([[232, 270], [232, 296]], 7, 5) + wires([[268, 257], [284, 257], [300, 273], [318, 273]], 4) + wires([[268, 309], [284, 309], [300, 293], [318, 293]], 4)} />
      </Part>

      {/* The other pages of the same file */}
      <Part name="pages" areas={[[44, 50, 116, 150], [160, 96, 158, 80]]}>
        <Line d={box(44, 74, 92, 126)} />
        <Line d={`M52 74V66H144V192H136M60 66V58H152V184H144M68 58V50H160V176H152`} />
        <Line soft d={repeat(12, (i) => `M54 ${88 + i * 9}h${[72, 66, 72, 40, 72, 58, 72, 72, 30, 72, 64, 48][i]}`)} />
        <Line d={wires([[160, 112], [234, 112], [280, 158], [318, 158]], 6) + vias(160, 112, 6)} />
      </Part>

      {/* Page numbers */}
      <Part name="numbers" areas={[[184, 146, 30, 82]]}>
        <Line d={box(184, 146, 30, 82) + repeat(8, (i) => box(188, 151 + i * 9.4, 7, 5)) + repeat(8, (i) => `M200 ${153.5 + i * 9.4}h10`)} />
        <Line d={wires([[214, 200], [262, 200], [278, 216], [318, 216]], 4)} />
      </Part>

      {/* Paper clip and punched holes */}
      <Part name="binding" areas={[[44, 222, 130, 178]]}>
        <Line d="M70 330V252a16 16 0 0 1 32 0V342a10 10 0 0 1 -20 0V262a5 5 0 0 1 10 0V326" />
        <Line d={box(124, 236, 40, 180) + repeat(3, (i) => circle(144, 262 + i * 54, 11) + circle(144, 262 + i * 54, 7))} />
        <Line soft d={repeat(2, (i) => `M144 ${276 + i * 54}v26`) + repeat(16, (i) => `M44 ${226 + i * 11}h${i % 4 ? 5 : 10}`)} />
        <Line d={wires([[164, 366], [268, 366], [284, 350], [318, 350]], 5)} />
      </Part>

      {/* The seal */}
      <Part name="seal" areas={[[866, 40, 116, 116], [802, 128, 80, 60]]}>
        <Line d={circle(924, 98, 54) + circle(924, 98, 49) + circle(924, 98, 32) + circle(924, 98, 28)} />
        <circle cx={924} cy={98} r={40.5} strokeWidth={9} strokeDasharray="1 4.09" className={FADE} />
        <Line d="M908 90l16 -8l16 8l-16 8zM908 99l16 8l16 -8M908 107l16 8l16 -8" />
        <Line d={wires([[802, 172], [842, 172], [878, 136]], 5)} />
      </Part>

      {/* The signature against the fingerprint of the file */}
      <Part name="signature" areas={[[862, 190, 214, 74], [862, 264, 214, 136]]}>
        <Line d={box(862, 190, 214, 74) + `M884 246h170M886 232l8 8M894 232l-8 8`} />
        <Line d="M906 238c10 -26 20 -34 22 -24s-14 30 -8 28s14 -22 20 -22s-6 18 0 18s10 -14 16 -14s-4 14 2 14s14 -24 22 -26s-8 28 0 26s12 -12 20 -12s4 10 14 8s16 -8 26 -8" />
        <Line d={wires([[969, 264], [969, 300]], 14, 5) + box(862, 300, 214, 110) + box(868, 306, 202, 110)} />
        <g className={FADE}>
          <path d={FINGERPRINT} strokeWidth={6} />
          <path d={FINGERPRINT} strokeWidth={4.4} strokeDasharray="6.4 9" strokeDashoffset={-0.8} className="stroke-stone-50" />
        </g>
        <Line d={wires([[802, 238], [826, 238], [838, 226], [862, 226]], 5) + wires([[802, 326], [826, 326], [838, 338], [862, 338]], 5)} />
      </Part>

      {/* Small parts that fill the board */}
      <Line d={chip(258, 34, 60, 40, 6) + wires([[298, 80], [298, 118], [312, 132], [330, 132]], 2, 3)} />
      <Line d={chip(806, 34, 44, 44, 5) + wires([[828, 84], [828, 116], [812, 132], [790, 132]], 3)} />
      <Line soft d={pads(186, 38, 5, 3, 8, 6) + pads(270, 90, 2, 4, 6, 4) + pads(196, 332, 6, 2, 8, 6)} />
      <Line soft d={pads(822, 262, 2, 6, 5, 4) + pads(842, 262, 1, 6, 5, 4) + pads(822, 352, 3, 5, 6, 5) + pads(286, 322, 3, 2, 6, 4) + pads(286, 178, 3, 3, 6, 4)} />
      <Line soft d={repeat(6, (i) => pads(401 + i * 63, 41, 1, 4, 7, 4))} />
      <Line soft d={pads(1000, 122, 6, 2, 8, 6) + pads(1000, 148, 6, 3, 8, 6)} />
      <Line d={pads(1092, 44, 1, 5, 16, 12, 0, 12) + pads(1095, 47, 1, 5, 10, 6, 0, 18)} />
      <Line d={box(1090, 190, 20, 220) + box(1094, 196, 12, 220)} />
      <Line soft d={repeat(26, (i) => `M1097 ${202 + i * 8}h6`)} />
      <Line d={vias(164, 366, 5) + vias(214, 200, 4) + vias(862, 226, 5) + vias(862, 338, 5) + vias(268, 257, 4) + vias(268, 309, 4)} />
    </svg>
  );
}

function Tab({ x, label }: { x: number; label: number }) {
  return (
    <>
      <Line d={box(x, 38, 46, 34) + box(x + 11, 46, 24, 18) + repeat(5, (i) => box(x + 4 + i * 8, 72, 5, 7))} />
      <Label x={x + 23} y={58}>{label}</Label>
      <Line d={repeat(5, (i) => `M${x + 6.5 + i * 8} 79v${PAGE.top - 79}`) } />
      <path d={box(x + 8, 92, 30, 11)} className={`fill-stone-50 ${FADE}`} />
    </>
  );
}
