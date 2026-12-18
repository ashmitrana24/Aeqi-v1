import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, expect, it, vi } from "vitest";
import type { ReactNode } from "react";

let pathname = "/app";
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => pathname,
}));
vi.mock("@/lib/api", () => ({
  api: {
    getCurrentUser: vi.fn().mockResolvedValue({ email: "a@example.com", full_name: "Ada", email_verified: true }),
    logout: vi.fn(),
  },
}));
vi.mock("@/components/theme-provider", () => ({ useTheme: () => ({ theme: "light", toggleTheme: vi.fn() }) }));

import { Header } from "@/components/header";

function wrap(ui: ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return <QueryClientProvider client={qc}>{ui}</QueryClientProvider>;
}

describe("Header", () => {
  it("shows both nav links at every width and marks the current page", () => {
    pathname = "/app/compare/123";
    render(wrap(<Header />));
    const nav = screen.getByRole("navigation", { name: "Main" });
    expect(nav.className).not.toMatch(/\bhidden\b/);
    expect(screen.getByRole("link", { name: "Compare" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("link", { name: "Documents" })).not.toHaveAttribute("aria-current");
  });

  it("treats a document report as part of Documents", () => {
    pathname = "/app/documents/abc";
    render(wrap(<Header />));
    expect(screen.getByRole("link", { name: "Documents" })).toHaveAttribute("aria-current", "page");
  });

  it("links the logo home with an accessible name", () => {
    render(wrap(<Header />));
    expect(screen.getByRole("link", { name: /Aeqi workbench home/ })).toHaveAttribute("href", "/app");
  });

  it("opens the account menu for a signed-in user", async () => {
    render(wrap(<Header />));
    expect(await screen.findByRole("button", { name: "User account menu" })).toBeInTheDocument();
  });
});
