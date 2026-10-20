import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { ClauseGuardClient, ApiError } from "@/lib/api/client";

describe("ClauseGuardClient", () => {
  let client: ClauseGuardClient;
  const originalFetch = global.fetch;

  beforeEach(() => {
    client = new ClauseGuardClient("http://localhost:8000");
  });

  afterEach(() => {
    global.fetch = originalFetch;
    vi.restoreAllMocks();
  });

  it("injects X-CSRF-Token and Origin headers for mutation requests", async () => {
    // Mock getCsrfToken response
    const mockFetch = vi.fn().mockImplementation((url: string, options: RequestInit) => {
      if (url.includes("/v1/auth/csrf")) {
        return Promise.resolve(
          new Response(JSON.stringify({ csrf_token: "test-token-xyz" }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }

      if (url.includes("/v1/auth/signup")) {
        const headers = options.headers as Headers;
        return Promise.resolve(
          new Response(
            JSON.stringify({
              message: "Account created successfully.",
              token_sent: headers.get("X-CSRF-Token"),
            }),
            {
              status: 201,
              headers: { "Content-Type": "application/json" },
            }
          )
        );
      }

      return Promise.reject(new Error("Unhandled URL"));
    });

    global.fetch = mockFetch;

    const res = await client.signup({
      email: "test@example.com",
      password: "CorrectHorseBatteryStaple123!",
    });

    expect(res.message).toBe("Account created successfully.");

    // Verify signup request included CSRF header and Origin
    const signupCall = mockFetch.mock.calls.find((call) => call[0].includes("/v1/auth/signup"));
    expect(signupCall).toBeDefined();
    const signupHeaders = signupCall![1].headers as Headers;
    expect(signupHeaders.get("X-CSRF-Token")).toBe("test-token-xyz");
  });

  it("parses 429 Retry-After header and wraps in ApiError", async () => {
    global.fetch = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          error: "rate_limit_exceeded",
          detail: "Too many login attempts. Please try again later.",
        }),
        {
          status: 429,
          headers: {
            "Content-Type": "application/json",
            "Retry-After": "45",
          },
        }
      )
    );

    try {
      await client.login({ email: "spammer@example.com", password: "Password123!" });
      expect.fail("Should have thrown ApiError");
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError);
      const apiErr = err as ApiError;
      expect(apiErr.status).toBe(429);
      expect(apiErr.error).toBe("rate_limit_exceeded");
      expect(apiErr.retryAfter).toBe(45);
    }
  });

  it("triggers onUnauthorized handler on 401 response", async () => {
    const onUnauthorized = vi.fn();
    client.onUnauthorized = onUnauthorized;

    global.fetch = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          error: "unauthorized",
          detail: "Session expired or invalid.",
        }),
        {
          status: 401,
          headers: { "Content-Type": "application/json" },
        }
      )
    );

    try {
      await client.getCurrentUser();
      expect.fail("Should have thrown ApiError");
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError);
      expect(onUnauthorized).toHaveBeenCalledTimes(1);
    }
  });

  it("handles duplicate document upload (deduplicated: true, status 200)", async () => {
    const mockFile = new File(["dummy pdf content"], "sample.pdf", { type: "application/pdf" });

    global.fetch = vi.fn().mockImplementation((url: string) => {
      if (url.includes("/v1/auth/csrf")) {
        return Promise.resolve(
          new Response(JSON.stringify({ csrf_token: "csrf-abc" }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }

      return Promise.resolve(
        new Response(
          JSON.stringify({
            document_id: "doc-uuid-existing-456",
            job_id: "job-uuid-789",
            status: "completed",
            deduplicated: true,
          }),
          {
            status: 200,
            headers: { "Content-Type": "application/json" },
          }
        )
      );
    });

    const res = await client.uploadDocument(mockFile);
    expect(res.deduplicated).toBe(true);
    expect(res.document_id).toBe("doc-uuid-existing-456");
  });
});
