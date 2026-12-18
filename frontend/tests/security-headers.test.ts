import { describe, expect, it } from "vitest";
import nextConfig from "../next.config";

async function headersFor(env: string) {
  const prev = process.env.NODE_ENV;
  (process.env as Record<string, string>).NODE_ENV = env;
  try {
    const rules = (await nextConfig.headers?.()) ?? [];
    const all = rules.find((r) => r.source === "/:path*");
    return Object.fromEntries((all?.headers ?? []).map((h) => [h.key.toLowerCase(), h.value]));
  } finally {
    (process.env as Record<string, string>).NODE_ENV = prev as string;
  }
}

describe("web security headers", () => {
  it("sends the baseline headers on every page", async () => {
    const h = await headersFor("production");
    expect(h["x-content-type-options"]).toBe("nosniff");
    expect(h["x-frame-options"]).toBe("DENY");
    expect(h["referrer-policy"]).toBe("strict-origin-when-cross-origin");
    expect(h["permissions-policy"]).toContain("camera=()");
  });

  it("has a same-origin CSP that forbids framing and plugins", async () => {
    const csp = (await headersFor("production"))["content-security-policy"];
    for (const directive of ["default-src 'self'", "frame-ancestors 'none'", "object-src 'none'", "base-uri 'self'", "form-action 'self'"]) {
      expect(csp).toContain(directive);
    }
    expect(csp).not.toContain("unsafe-eval");
    // Only third-party origin: landing-page customer photos, images only.
    expect(csp.match(/https?:\/\/[^\s;]+/g)).toEqual(["https://images.unsplash.com"]);
    expect(csp).toMatch(/img-src [^;]*https:\/\/images\.unsplash\.com/);
  });

  it("allows eval only in development (React Refresh needs it)", async () => {
    expect((await headersFor("development"))["content-security-policy"]).toContain("'unsafe-eval'");
  });
});
