import { render } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeAll, describe, expect, it, vi } from "vitest";

vi.mock("@/lib/api", () => ({ api: { getMe: vi.fn().mockRejectedValue(new Error("no api")) } }));

vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  useSearchParams: () => new URLSearchParams(),
}));

import Home from "@/app/page";
import LoginPage from "@/app/login/page";
import PrivacyPage from "@/app/privacy/page";
import TermsPage from "@/app/terms/page";
import AboutPage from "@/app/about/page";
import BenchmarksPage from "@/app/benchmarks/page";
import BlogPage from "@/app/blog/page";
import PostPage from "@/app/blog/[slug]/page";
import ChecksPage from "@/app/checks/page";
import DocsPage from "@/app/docs/page";
import PricingPage from "@/app/pricing/page";
import SamplesPage from "@/app/samples/page";
import { POSTS } from "@/lib/constants/blog";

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

const PAGES: [string, React.ReactElement][] = [
  ["home", <Home key="h" />],
  ["login", <LoginPage key="l" />],
  ["privacy", <PrivacyPage key="p" />],
  ["terms", <TermsPage key="t" />],
  ["about", <AboutPage key="a" />],
  ["benchmarks", <BenchmarksPage key="b" />],
  ["blog", <BlogPage key="bl" />],
  ["checks", <ChecksPage key="c" />],
  ["docs", <DocsPage key="d" />],
  ["pricing", <PricingPage key="pr" />],
  ["samples", <SamplesPage key="s" />],
];

function expectHonest(text: string) {
  for (const claim of FALSE_CLAIMS) expect(text).not.toMatch(claim);
  // Scanned files are not read yet.
  expect(text).not.toMatch(/\bOCR\b/);
}

describe("public pages make no false claims", () => {
  it.each(PAGES)("%s", (_name, page) => expectHonest(html(page)));

  it.each(POSTS.map((post) => post.slug))("blog post %s", async (slug) => {
    expectHonest(html(await PostPage({ params: Promise.resolve({ slug }) })));
  });
});
