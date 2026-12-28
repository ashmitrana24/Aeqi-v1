import { readFileSync } from "node:fs";
import path from "node:path";
import { render, screen } from "@testing-library/react";
import { beforeAll, describe, expect, it, vi } from "vitest";

import { CtaSection } from "@/components/landing/CtaSection";

beforeAll(() => {
  vi.stubGlobal("IntersectionObserver", class { observe() {} disconnect() {} unobserve() {} });
});

describe("CtaSection", () => {
  it("shows the sample fully checked before any scrolling", () => {
    render(<CtaSection />);
    expect(screen.getByText("4 to review first")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: /four problems/ })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Get started" })).toHaveAttribute("href", "/login");
  });

  // Moving blurred layers here dropped scrolling to 19 frames a second without a GPU.
  it("uses no blur, filter or endless animation", () => {
    for (const file of ["CtaSection.tsx", "ContractScanSheet.tsx"]) {
      const source = readFileSync(path.resolve(import.meta.dirname, "../src/components/landing", file), "utf8");
      expect(source).not.toMatch(/blur-|backdrop-|feTurbulence|<filter|mix-blend|infinite|animate-/);
    }
  });
});
