import { readFileSync } from "node:fs";
import path from "node:path";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { beforeAll, describe, expect, it, vi } from "vitest";

import { BenchmarkSection } from "@/components/landing/BenchmarkSection";
import { BENCHMARK_VIEWS, formatPercent, percent } from "@/lib/constants/benchmarks";

type Count = { hits: number; total: number };

function load(name: string) {
  return JSON.parse(readFileSync(path.resolve(import.meta.dirname, "../../eval/results", name), "utf8"));
}

const integrity = load("integrity_calibration_20261228.json");
const tamper = load("independent_tamper_20261228.json");
const cuad = load("cuad_band_20261228.json");

function add(a: Count, b: Count): Count {
  return { hits: a.hits + b.hits, total: a.total + b.total };
}

/** The measured count for a result, read from the saved evaluation files. */
function measured(id: string): Count {
  if (id === "cuad_all") return cuad.flagged;
  if (id in tamper.summary) return tamper.summary[id];
  if (id === "clean_synthetic" || id === "clean_cuad") {
    const threshold = String(integrity.shipped_threshold);
    return add(integrity.threshold_sweep_train_val[threshold][id], integrity.test.bands_at_shipped_threshold[id]);
  }
  return add(integrity.train_val.recall_by_tamper[id].scored, integrity.test.recall_by_tamper[id].scored);
}

const view = (id: string) => BENCHMARK_VIEWS.find((v) => v.id === id)!;

beforeAll(() => {
  vi.stubGlobal("IntersectionObserver", class { observe() {} disconnect() {} unobserve() {} });
});

describe("benchmark figures match the saved evaluation files", () => {
  it.each(BENCHMARK_VIEWS.flatMap((v) => v.results.map((r) => [v.id, r.id, r] as const)))(
    "%s: %s",
    (_view, id, result) => {
      const { hits, total } = measured(id);
      expect({ hits: result.hits, total: result.total }).toEqual({ hits, total });
    },
  );

  it("leaves out no alteration that was measured", () => {
    const all = Object.keys(tamper.summary).filter((k) => tamper.summary[k].measure === "recall");
    expect(view("altered").results.map((r) => r.id).sort()).toEqual(all.sort());
    const planted = Object.keys(integrity.test.recall_by_tamper);
    expect(view("planted").results.map((r) => r.id).sort()).toEqual(planted.sort());
  });

  it("states the right figures in the text", () => {
    const flagged = view("false-alarms");
    expect(flagged.headline).toBe(`${cuad.flagged.hits} of ${cuad.flagged.total}`);
    expect(flagged.caution).toContain(
      `Of the ${cuad.flagged.hits}, ${cuad.bands.medium.hits} scored medium and ${cuad.bands.high.hits} scored high`,
    );
    expect(view("planted").facts[0].value).toBe(
      `${integrity.documents} PDFs, ${measured("clean_synthetic").total + measured("clean_cuad").total} left clean`,
    );
    for (const file of [integrity, tamper, cuad]) {
      expect(file.created_at.slice(0, 10)).toBe("2026-12-28");
      expect(file.git_commit.slice(0, 7)).toBe("e4336ab");
    }
    for (const v of BENCHMARK_VIEWS) {
      expect(v.facts[2].value).toBe("28 Dec 2026, commit e4336ab");
      const worst = [...v.results].sort((a, b) => (percent(a) - percent(b)) * (v.lowerIsBetter ? -1 : 1))[0];
      expect(v.facts.at(-1)!.value).toBe(`${worst.label}, ${worst.hits} of ${worst.total}`);
      for (const r of v.results) expect(percent(r)).toBeLessThanOrEqual(v.axisMax);
    }
  });

  it("never rounds a miss up to 100% or a hit down to 0%", () => {
    expect(formatPercent({ hits: 9999, total: 10000 })).toBe("99.9%");
    expect(formatPercent({ hits: 0, total: 120 })).toBe("0%");
    expect(formatPercent({ hits: 39, total: 47 })).toBe("83.0%");
  });
});

describe("BenchmarkSection", () => {
  it("switches the chart with the cards, by mouse and by keyboard", () => {
    render(<BenchmarkSection />);
    const panel = screen.getByRole("tabpanel");
    const tabs = screen.getAllByRole("tab");
    expect(within(panel).getAllByText("Deleted clauses").length).toBeGreaterThan(0);

    fireEvent.click(tabs[1]);
    expect(within(panel).queryByText("Deleted clauses")).toBeNull();
    expect(within(panel).getAllByText("Clipped text").length).toBeGreaterThan(0);

    fireEvent.keyDown(tabs[1], { key: "ArrowRight" });
    expect(tabs[2]).toHaveAttribute("aria-selected", "true");
    expect(tabs[2]).toHaveFocus();
    expect(within(panel).getAllByText("All CUAD contracts").length).toBeGreaterThan(0);
  });

  it("is the target of the navigation link", () => {
    const { container } = render(<BenchmarkSection />);
    expect(container.querySelector("#benchmarks")).not.toBeNull();
  });
});
