import { describe, expect, it, vi } from "vitest";
import { assertE2EMailBackendSafe, E2E_REAL_EMAIL_ERROR } from "../e2e/mail-guard";

describe("E2E mail backend safety guard", () => {
  it("fails fast when API reports MAIL_BACKEND=smtp", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ status: "ok", postgres: "ok", redis: "ok", mail_backend: "smtp" }),
    } as unknown as Response);

    await expect(assertE2EMailBackendSafe("http://localhost:8000", mockFetch)).rejects.toThrow(
      E2E_REAL_EMAIL_ERROR,
    );
  });

  it("allows E2E run when API reports MAIL_BACKEND=console", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ status: "ok", postgres: "ok", redis: "ok", mail_backend: "console" }),
    } as unknown as Response);

    await expect(
      assertE2EMailBackendSafe("http://localhost:8000", mockFetch),
    ).resolves.toBeUndefined();
  });
});
