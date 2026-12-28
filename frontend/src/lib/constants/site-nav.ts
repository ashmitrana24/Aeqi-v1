/** Every link in the navigation bar. `tests/site-pages.test.tsx` checks that each page exists. */
export const RESOURCE_LINKS = [
  { name: "Blog", href: "/blog", hint: "What we learn from testing" },
  { name: "Benchmarks", href: "/benchmarks", hint: "What it finds and misses" },
  { name: "Checks", href: "/checks", hint: "Every check, with examples" },
  { name: "Samples", href: "/samples", hint: "Three contracts to try" },
] as const;

export const ABOUT_LINK = { name: "About", href: "/about" } as const;
export const PRICING_LINK = { name: "Pricing", href: "/pricing" } as const;
export const DOCS_LINK = { name: "Docs", href: "/docs" } as const;

/** Public contact address, chosen by the owner. */
export const CONTACT_EMAIL = "ashmit.rana2019@gmail.com";

/** The one short row in the footer. */
export const FOOTER_LINKS = [
  ABOUT_LINK,
  { name: "Checks", href: "/checks" },
  DOCS_LINK,
  PRICING_LINK,
  { name: "Privacy", href: "/privacy" },
  { name: "Terms", href: "/terms" },
] as const;

export const NAV_LINKS = [ABOUT_LINK, ...RESOURCE_LINKS, PRICING_LINK, DOCS_LINK];
