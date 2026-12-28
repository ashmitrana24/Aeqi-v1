import { readFileSync } from "fs";
import path from "path";
import { describe, expect, it } from "vitest";

// Guards the workbench palette: every text/background pairing the app uses
// must meet WCAG AA (4.5:1 for body text) in both light and dark mode.

const css = readFileSync(path.resolve(import.meta.dirname, "../src/app/globals.css"), "utf8");

function block(selector: string): Record<string, string> {
  const start = css.indexOf(`${selector} {`);
  if (start < 0) throw new Error(`selector ${selector} not found`);
  const end = css.indexOf("}", start);
  const out: Record<string, string> = {};
  for (const m of css.slice(start, end).matchAll(/(--[a-z0-9-]+):\s*(#[0-9a-fA-F]{6})\s*;/g)) {
    out[m[1]] = m[2].toLowerCase();
  }
  return out;
}

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

const TEXT_ON_SURFACE: Array<[string, string]> = [
  ["--text-primary", "--bg-app"],
  ["--text-primary", "--bg-card"],
  ["--text-primary", "--bg-card-muted"],
  ["--text-secondary", "--bg-card"],
  ["--text-secondary", "--bg-card-muted"],
  ["--text-muted", "--bg-app"],
  ["--text-muted", "--bg-card"],
  ["--text-muted", "--bg-card-muted"],
  ["--accent", "--bg-card"],
  ["--accent", "--bg-app"],
  ["--accent", "--accent-subtle"],
  ["--accent-fg", "--accent"],
  ["--accent-fg", "--accent-hover"],
  ["--sev-critical-text", "--sev-critical-bg"],
  ["--sev-high-text", "--sev-high-bg"],
  ["--sev-medium-text", "--sev-medium-bg"],
  ["--sev-low-text", "--sev-low-bg"],
];

describe.each([":root", ".dark"])("%s tokens", (selector) => {
  const tokens = block(selector);

  it.each(TEXT_ON_SURFACE)("%s on %s meets 4.5:1", (fg, bg) => {
    expect(tokens[fg], `${fg} missing`).toBeDefined();
    expect(tokens[bg], `${bg} missing`).toBeDefined();
    expect(contrast(tokens[fg], tokens[bg])).toBeGreaterThanOrEqual(4.5);
  });

  it("uses no slate, zinc or indigo hues", () => {
    const banned = [
      "#4f46e5", "#4338ca", "#6366f1", "#eef2ff", "#1e1b4b", // indigo
      "#0f172a", "#475569", "#64748b", "#e2e8f0", "#cbd5e1", "#f8fafc", // slate
      "#09090b", "#121215", "#18181b", "#27272a", "#3f3f46", "#a1a1aa", "#71717a", // zinc
    ];
    for (const v of Object.values(tokens)) expect(banned).not.toContain(v);
  });
});

// The public site tints each section with one hue. Its text must stay readable on both tints.
describe.each([".hue-sky", ".hue-sage", ".hue-apricot"])("%s", (selector) => {
  const hue = block(selector);

  it.each(["--hue-wash", "--hue-tint"])("ink and body text on %s meet 4.5:1", (surface) => {
    expect(contrast(hue["--hue-ink"], hue[surface])).toBeGreaterThanOrEqual(4.5);
    expect(contrast("#57534d", hue[surface])).toBeGreaterThanOrEqual(4.5); // stone-600
  });
});
