import { existsSync, readFileSync, readdirSync } from "node:fs";
import path from "node:path";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeAll, describe, expect, it, vi } from "vitest";

vi.mock("@/lib/api", () => ({ api: { getMe: vi.fn().mockRejectedValue(new Error("no api")) } }));

import Home from "@/app/page";
import AboutPage from "@/app/about/page";
import BenchmarksPage from "@/app/benchmarks/page";
import BlogPage from "@/app/blog/page";
import PostPage from "@/app/blog/[slug]/page";
import ChecksPage from "@/app/checks/page";
import DocsPage from "@/app/docs/page";
import PricingPage from "@/app/pricing/page";
import SamplesPage from "@/app/samples/page";
import { Footer } from "@/components/landing/Footer";
import { Navbar } from "@/components/landing/Navbar";
import { formatDate, FLAGGED_BY_TYPE, POSTS } from "@/lib/constants/blog";
import { CHECK_GROUPS } from "@/lib/constants/checks";
import { RESULT_SETS } from "@/lib/constants/more-benchmarks";
import { SAMPLES } from "@/lib/constants/samples";
import { SCORE_BANDS } from "@/lib/constants/score-bands";
import { CONTACT_EMAIL, NAV_LINKS } from "@/lib/constants/site-nav";

const ROOT = path.resolve(import.meta.dirname, "../..");
const read = (file: string) => readFileSync(path.join(ROOT, file), "utf8");
const results = (name: string) => JSON.parse(read(`eval/results/${name}`));

const PAGES: Record<string, React.ReactElement> = {
  "/": <Home />,
  "/about": <AboutPage />,
  "/benchmarks": <BenchmarksPage />,
  "/blog": <BlogPage />,
  "/checks": <ChecksPage />,
  "/docs": <DocsPage />,
  "/pricing": <PricingPage />,
  "/samples": <SamplesPage />,
};

beforeAll(async () => {
  vi.stubGlobal("matchMedia", () => ({ matches: true, addEventListener() {}, removeEventListener() {} }));
  vi.stubGlobal("IntersectionObserver", class { observe() {} disconnect() {} unobserve() {} });
  for (const { slug } of POSTS) {
    PAGES[`/blog/${slug}`] = await PostPage({ params: Promise.resolve({ slug }) });
  }
});

function show(ui: React.ReactElement) {
  return render(<QueryClientProvider client={new QueryClient()}>{ui}</QueryClientProvider>);
}

describe("links between public pages", () => {
  it("has a page for every navigation link", () => {
    for (const { href } of NAV_LINKS) expect(Object.keys(PAGES)).toContain(href);
  });

  it("points every link on every page at something that exists", () => {
    const otherRoutes = ["/app", "/login", "/signup", "/privacy", "/terms"];
    const ids = new Map<string, Set<string>>();
    const links: [from: string, href: string][] = [];
    for (const [route, page] of Object.entries(PAGES)) {
      const { container, unmount } = show(page);
      ids.set(route, new Set([...container.querySelectorAll("[id]")].map((el) => el.id)));
      container.querySelectorAll("a[href]").forEach((a) => links.push([route, a.getAttribute("href")!]));
      unmount();
    }
    expect(links.length).toBeGreaterThan(100);
    const broken = links.filter(([from, href]) => {
      if (href === `mailto:${CONTACT_EMAIL}`) return false;
      if (href.startsWith("/samples/")) return !existsSync(path.join(ROOT, "frontend/public", href));
      const [target, hash] = href.split("#");
      const route = target.split("?")[0] || from;
      if (otherRoutes.includes(route)) return false;
      return !ids.has(route) || (hash !== undefined && !ids.get(route)!.has(hash));
    });
    expect(broken).toEqual([]);
  });

  it("does not send people to the code, which others may not use", () => {
    for (const page of Object.values(PAGES)) {
      const { container, unmount } = show(page);
      expect(container.innerHTML).not.toMatch(/github\.com|git clone|open source|on your own computer/i);
      unmount();
    }
  });

  it("names results files that exist", () => {
    for (const { source } of RESULT_SETS) expect(existsSync(path.join(ROOT, "eval/results", source)), source).toBe(true);
  });
});

describe("navigation bar", () => {
  it("opens the resources menu by keyboard and closes it with Escape", () => {
    show(<Navbar />);
    const button = screen.getByRole("button", { name: "Resources" });
    expect(button).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(button);
    expect(button).toHaveAttribute("aria-expanded", "true");
    const blog = screen.getByRole("link", { name: /^Blog/ });
    blog.focus();
    fireEvent.keyDown(blog, { key: "Escape" });
    expect(button).toHaveAttribute("aria-expanded", "false");
    expect(button).toHaveFocus();
  });

  it("lists every page in the phone menu", () => {
    const { container } = show(<Navbar />);
    fireEvent.click(screen.getByRole("button", { name: "Toggle menu" }));
    const menu = container.querySelector<HTMLElement>("#mobile-menu")!;
    const hrefs = within(menu).getAllByRole("link").map((a) => a.getAttribute("href"));
    expect(hrefs.sort()).toEqual(NAV_LINKS.map((l) => l.href).sort());
  });
});

describe("footer", () => {
  it("has one short row of links, a contact, one button and the legal notice", () => {
    const { container } = show(<Footer />);
    const row = within(screen.getByRole("navigation", { name: "Footer" })).getAllByRole("link");
    expect(row.map((a) => [a.textContent, a.getAttribute("href")])).toEqual([
      ["About", "/about"],
      ["Checks", "/checks"],
      ["Docs", "/docs"],
      ["Pricing", "/pricing"],
      ["Privacy", "/privacy"],
      ["Terms", "/terms"],
    ]);
    expect(screen.getByRole("link", { name: CONTACT_EMAIL }).getAttribute("href")).toBe(`mailto:${CONTACT_EMAIL}`);
    expect(screen.getByRole("link", { name: "Get started" }).getAttribute("href")).toBe("/login");
    expect(container.textContent).toContain("It is not legal advice.");
  });

  it("shows the finished drawing when animations are turned off", () => {
    const { container } = show(<Footer />);
    expect(container.querySelector("svg[data-phase]")?.getAttribute("data-phase")).toBe("drawn");
  });
});

describe("page content matches the product", () => {
  it("lists every check the engine has, under the same title", () => {
    const catalog = read("backend/src/clauseguard/risk/catalog.py");
    const engine = [...catalog.matchAll(/type="(\w+)",\s+category="(\w+)",\s+title="([^"]+)"/g)]
      .filter(([, id]) => id !== "detector_error")
      .map(([, id, category, title]) => [id, category === "tampering" ? "file" : "wording", title]);
    const rules = read("backend/src/clauseguard/risk/clause_risk.py");
    const terms = [...rules.matchAll(/ClauseRiskRule\(\s+"(\w+)", "([^"]+)"/g)].map(([, id, title]) => [id, "terms", title]);
    expect(engine.length).toBe(19);
    expect(terms.length).toBe(7);
    const page = CHECK_GROUPS.flatMap((g) => g.checks.map((c) => [c.id, g.id, c.title]));
    expect(page.sort()).toEqual([...engine, ...terms].sort());
  });

  it("uses the engine's score limits", () => {
    const config = read("backend/src/clauseguard/config.py");
    const risk = read("backend/src/clauseguard/risk/clause_risk.py");
    expect(config).toContain(`risk_medium_threshold: int = Field(default=${SCORE_BANDS.integrity.medium},`);
    expect(config).toContain(`risk_high_threshold: int = Field(default=${SCORE_BANDS.integrity.high},`);
    expect(risk).toContain(`MEDIUM_BAND_SCORE = ${SCORE_BANDS.clauseRisk.medium}\n`.trim());
    expect(risk).toContain(`HIGH_BAND_SCORE = ${SCORE_BANDS.clauseRisk.high}\n`.trim());
  });

  it("says which checks never count towards the score", () => {
    // Findings of these types are always low, and low findings are not scored.
    const word = read("backend/src/clauseguard/parsing/word.py");
    const parties = read("backend/src/clauseguard/consistency/parties.py");
    expect(word).toMatch(/"word_comments",\s+Severity\.LOW/);
    expect(parties).toMatch(/type="unknown_party_entity",\s+severity=Severity\.LOW/);
    const rules = results("clause_risk.json").rules;
    const unscored = Object.keys(rules).filter((id) => !rules[id].adds_to_score);
    const said = CHECK_GROUPS.flatMap((g) => g.checks).filter((c) => /adds nothing to the score|possible” only/.test(c.limit ?? ""));
    expect(said.map((c) => c.id).sort()).toEqual(
      ["word_comments", "unknown_party_entity", "broad_non_compete", ...unscored].sort(),
    );
  });

  it("shows the findings the engine gives for each sample", () => {
    const saved = results("sample_findings.json").samples;
    expect(SAMPLES.map((s) => s.file).sort()).toEqual(saved.map((s: { file: string }) => s.file).sort());
    for (const sample of SAMPLES) {
      const real = saved.find((s: { file: string }) => s.file === sample.file);
      expect({ pages: sample.pages, clauses: sample.clauses, score: sample.score, band: sample.band }).toEqual({
        pages: real.pages, clauses: real.clauses, score: real.score, band: real.band,
      });
      const key = (f: { type: string; severity: string; title: string }) => `${f.type} ${f.severity} ${f.title}`;
      expect(sample.findings.map(key).sort()).toEqual(real.findings.map(key).sort());
    }
  });
});

describe("figures match the saved evaluation files", () => {
  const set = (id: string) => RESULT_SETS.find((s) => s.id === id)!;
  const counts = (rows: { id: string; hits: number; total: number }[]) =>
    Object.fromEntries(rows.map((r) => [r.id, [r.hits, r.total]]));

  it("risky terms", () => {
    const { rules, contracts } = results("clause_risk.json");
    expect(counts(set("terms").rows)).toEqual(
      Object.fromEntries(Object.entries<{ correct: number; hits: number }>(rules).map(([id, r]) => [id, [r.correct, r.hits]])),
    );
    expect(set("terms").summary).toContain(`${contracts} public contracts`);
  });

  it("compare", () => {
    const { headline_metrics: m, git_commit, date } = results("compare_results_latest.json");
    const kinds = Object.entries<{ detected: number; ground_truth: number }>(m.per_edit_type);
    expect(counts(set("compare").rows)).toEqual(
      Object.fromEntries(kinds.map(([id, k]) => [id, [k.detected, k.ground_truth]])),
    );
    expect(set("compare").headline).toContain(
      `${m.detected_ground_truth_material_changes} of ${m.total_ground_truth_material_changes}`,
    );
    expect(set("compare").caution).toContain(`${m.total_detected_material_changes} changes in total, and ${m.pure_false_positives}`);
    expect(set("compare").measured).toContain(git_commit.slice(0, 7));
    expect(date.slice(0, 10)).toBe("2026-11-29");
  });

  it("clause labels, leaving out no topic with 40 or more examples", () => {
    const { test } = results("final_honest_evaluation.json");
    const labels = Object.entries<{ tp: number; fp: number; support: number }>(test.labels).filter(([, l]) => l.support >= 40);
    expect(counts(set("labels").rows)).toEqual(Object.fromEntries(labels.map(([id, l]) => [id, [l.tp, l.tp + l.fp]])));
    expect(set("labels").headline).toContain(`${test.total_tp} of ${test.total_tp + test.total_fp}`);
    expect(set("labels").caution).toContain(`${test.total_fn} of the ${test.total_tp + test.total_fn}`);
  });

  it("blog posts", () => {
    const cuad = results("cuad_band_20261228.json");
    expect(Object.fromEntries(FLAGGED_BY_TYPE.map((r) => [r.id, r.hits]))).toEqual(cuad.flagged_contracts_by_finding_type);
    const text = JSON.stringify(POSTS[0]);
    expect(text).toContain(`Aeqi flagged ${cuad.flagged.hits} of them`);
    expect(text).toContain(`${cuad.bands.medium.hits} scored medium and ${cuad.bands.high.hits} scored high. The other ${cuad.bands.low.hits}`);
    expect(formatDate("2026-12-28")).toBe("28 December 2026");
  });
});

describe("interactive parts", () => {
  it("marks and unmarks the findings in a sample", () => {
    show(<SamplesPage />);
    fireEvent.click(screen.getByRole("tab", { name: /Edited after it was made/ }));
    expect(screen.getByText("Hidden in the file")).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "As printed" }));
    expect(screen.getByText("Hidden in the file").closest("[aria-hidden=true]")).not.toBeNull();
  });

  it("changes the band with the slider and with the score", () => {
    show(<DocsPage />);
    const slider = screen.getByRole("slider");
    fireEvent.change(slider, { target: { value: "50" } });
    expect(slider).toHaveAttribute("aria-valuetext", "50, medium");
    fireEvent.click(screen.getByRole("button", { name: "Clause risk score" }));
    expect(slider).toHaveAttribute("aria-valuetext", "50, high");
  });

  // Moving blurred layers once dropped scrolling to 19 frames a second.
  it("uses no blur, filter or endless animation", () => {
    const dir = path.join(ROOT, "frontend/src/components/site");
    for (const file of readdirSync(dir)) {
      expect(readFileSync(path.join(dir, file), "utf8"), file).not.toMatch(/blur-|backdrop-|<filter|mix-blend|infinite|animate-/);
    }
  });
});
