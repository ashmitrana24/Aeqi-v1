import { render } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeAll, describe, expect, it, vi } from "vitest";

vi.mock("@/lib/api", () => ({ api: { getMe: vi.fn().mockRejectedValue(new Error("no api")) } }));

import Home from "@/app/page";
import PrivacyPage from "@/app/privacy/page";
import TermsPage from "@/app/terms/page";

/** Claims that are not true of the product today. Remove one only when it becomes true. */
const FALSE_CLAIMS = [
  /SOC ?2/i, /HIPAA/i, /AICPA/i, /penetration test/i, /F500/i, /trusted by/i,
  /Brex|Mercury|Upstart|Amgen|Checkr|First American|Opendoor|Ironclad/i,
  /npm install|pip install|brew install|go get/i, /webhook/i, /forged/i, /fraud probability/i,
  /own VPC/i, /court-ready/i, /zero false/i, /free trial|try for free/i, /85\.54|5\.51/,
];

beforeAll(() => {
  vi.stubGlobal("matchMedia", () => ({ matches: true, addEventListener() {}, removeEventListener() {} }));
  vi.stubGlobal("IntersectionObserver", class { observe() {} disconnect() {} unobserve() {} });
});

function html(ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>).container.innerHTML;
}

describe("public pages make no false claims", () => {
  it.each([["home", <Home key="h" />], ["privacy", <PrivacyPage key="p" />], ["terms", <TermsPage key="t" />]])(
    "%s",
    (_name, page) => {
      const text = html(page);
      for (const claim of FALSE_CLAIMS) expect(text).not.toMatch(claim);
    },
  );

  it("does not say scanned files are read", () => {
    for (const page of [<Home key="h" />, <PrivacyPage key="p" />, <TermsPage key="t" />]) {
      expect(html(page)).not.toMatch(/\bOCR\b/);
    }
  });
});
