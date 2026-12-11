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
    expect(mockFetch).toHaveBeenCalledTimes(1);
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
    expect(mockFetch).toHaveBeenCalledTimes(1);
  });

  it("rejects any string other than exact 'console'", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ status: "ok", mail_backend: "CONSOLE" }),
    } as unknown as Response);

    await expect(
      assertE2EMailBackendSafe("http://localhost:8000", mockFetch, { retryDelayMs: 0 }),
    ).rejects.toThrow(E2E_REAL_EMAIL_ERROR);
  });

  it("rejects when mail_backend field is missing", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ status: "ok", postgres: "ok", redis: "ok" }),
    } as unknown as Response);

    await expect(
      assertE2EMailBackendSafe("http://localhost:8000", mockFetch, { retryDelayMs: 0 }),
    ).rejects.toThrow(E2E_REAL_EMAIL_ERROR);
  });

  it("rejects after single retry when request fails", async () => {
    const mockFetch = vi.fn().mockRejectedValue(new Error("ECONNREFUSED"));

    await expect(
      assertE2EMailBackendSafe("http://localhost:8000", mockFetch, { retryDelayMs: 0 }),
    ).rejects.toThrow(E2E_REAL_EMAIL_ERROR);
    expect(mockFetch).toHaveBeenCalledTimes(2);
  });

  it("rejects after single retry when request times out", async () => {
    const mockFetch = vi.fn().mockImplementation(() => new Promise(() => {}));

    await expect(
      assertE2EMailBackendSafe("http://localhost:8000", mockFetch, {
        timeoutMs: 20,
        retryDelayMs: 0,
      }),
    ).rejects.toThrow(E2E_REAL_EMAIL_ERROR);
    expect(mockFetch).toHaveBeenCalledTimes(2);
  });

  it("rejects after single retry when response is invalid JSON", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => {
        throw new SyntaxError("Unexpected token < in JSON");
      },
    } as unknown as Response);

    await expect(
      assertE2EMailBackendSafe("http://localhost:8000", mockFetch, { retryDelayMs: 0 }),
    ).rejects.toThrow(E2E_REAL_EMAIL_ERROR);
    expect(mockFetch).toHaveBeenCalledTimes(2);
  });

  it("rejects after single retry when response is non-2xx", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 503,
      json: async () => ({ detail: "Service Unavailable" }),
    } as unknown as Response);

    await expect(
      assertE2EMailBackendSafe("http://localhost:8000", mockFetch, { retryDelayMs: 0 }),
    ).rejects.toThrow(E2E_REAL_EMAIL_ERROR);
    expect(mockFetch).toHaveBeenCalledTimes(2);
  });

  it("allows E2E run when first attempt fails and single retry returns console", async () => {
    const mockFetch = vi
      .fn()
      .mockRejectedValueOnce(new Error("ECONNREFUSED"))
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({ status: "ok", mail_backend: "console" }),
      } as unknown as Response);

    await expect(
      assertE2EMailBackendSafe("http://localhost:8000", mockFetch, { retryDelayMs: 0 }),
    ).resolves.toBeUndefined();
    expect(mockFetch).toHaveBeenCalledTimes(2);
  });
});
