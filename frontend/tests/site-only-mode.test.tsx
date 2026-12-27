import { render, screen } from "@testing-library/react";
import { NextRequest } from "next/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import nextConfig from "../next.config";
import OpeningSoonPage from "@/app/opening-soon/page";
import { config, middleware } from "@/middleware";

vi.mock("@/lib/api", () => ({ api: { getMe: vi.fn() } }));
vi.mock("@/components/landing/Navbar", () => ({ Navbar: () => null }));

const APP_PATHS = ["/app", "/app/documents/1", "/login", "/login?mode=signup", "/forgot-password", "/reset-password?token=x", "/verify-email?token=x"];

function visit(path: string) {
  const location = middleware(new NextRequest(`https://aeqi.test${path}`)).headers.get("location");
  return location ? new URL(location) : null;
}

afterEach(() => vi.unstubAllEnvs());

describe("site-only mode (NEXT_PUBLIC_APP_OPEN=false)", () => {
  it.each(APP_PATHS)("sends %s to the opening-soon page without its query", (path) => {
    vi.stubEnv("NEXT_PUBLIC_APP_OPEN", "false");
    const target = visit(path);
    expect(target?.pathname).toBe("/opening-soon");
    expect(target?.search).toBe("");
  });

  it("does not loop on the opening-soon page", () => {
    vi.stubEnv("NEXT_PUBLIC_APP_OPEN", "false");
    expect(visit("/opening-soon")).toBeNull();
  });

  it("runs on every page that needs the API", () => {
    for (const path of ["/app/:path*", "/login", "/forgot-password", "/reset-password", "/verify-email", "/opening-soon"]) {
      expect(config.matcher).toContain(path);
    }
  });

  it("does not proxy /api to a server that is not there", async () => {
    vi.stubEnv("NEXT_PUBLIC_APP_OPEN", "false");
    expect(await nextConfig.rewrites?.()).toEqual([]);
  });

  it("says plainly that the app is not open and collects nothing", () => {
    const { container } = render(<OpeningSoonPage />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(/not open yet/i);
    expect(container.querySelector("form, input")).toBeNull();
  });
});

describe("a Vercel build", () => {
  async function appOpenSetting(api: string) {
    vi.resetModules();
    vi.stubEnv("VERCEL", "1");
    vi.stubEnv("INTERNAL_API_URL", api);
    vi.stubEnv("NEXT_PUBLIC_APP_OPEN", undefined);
    return (await import("../next.config")).default.env?.NEXT_PUBLIC_APP_OPEN;
  }

  it("closes the app by itself when no API address is set", async () => {
    expect(await appOpenSetting("")).toBe("false");
  });

  it("opens it when an API address is set", async () => {
    expect(await appOpenSetting("https://api.test")).toBe("true");
  });
});

describe("app open (default)", () => {
  it("still asks signed-out visitors to log in, and leaves public auth pages alone", () => {
    expect(visit("/app")?.pathname).toBe("/login");
    for (const path of ["/login", "/forgot-password", "/reset-password", "/verify-email"]) {
      expect(visit(path)).toBeNull();
    }
  });

  it("sends an old opening-soon link to log in", () => {
    expect(visit("/opening-soon")?.pathname).toBe("/login");
  });

  it("proxies /api", async () => {
    expect(await nextConfig.rewrites?.()).toHaveLength(1);
  });
});
