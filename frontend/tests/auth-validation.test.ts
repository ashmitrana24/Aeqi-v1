import { describe, it, expect } from "vitest";
import { isValidNextPath, sanitizeNextPath, formatPasswordReason } from "@/lib/utils";

describe("Open Redirect Protection (sanitizeNextPath)", () => {
  it("allows valid same-origin relative paths starting with /", () => {
    expect(isValidNextPath("/app")).toBe(true);
    expect(sanitizeNextPath("/app")).toBe("/app");

    expect(isValidNextPath("/app/documents/doc-123")).toBe(true);
    expect(sanitizeNextPath("/app/documents/doc-123")).toBe("/app/documents/doc-123");

    expect(isValidNextPath("/app/settings")).toBe(true);
    expect(sanitizeNextPath("/app/settings")).toBe("/app/settings");
  });

  it("rejects protocol-relative URLs starting with //", () => {
    expect(isValidNextPath("//evil.com")).toBe(false);
    expect(sanitizeNextPath("//evil.com")).toBe("/app");
    expect(sanitizeNextPath("//attacker.org/phish")).toBe("/app");
  });

  it("rejects absolute URLs with http or https schemes", () => {
    expect(isValidNextPath("https://evil.com/phish")).toBe(false);
    expect(sanitizeNextPath("https://evil.com/phish")).toBe("/app");
    expect(isValidNextPath("http://attacker.com")).toBe(false);
    expect(sanitizeNextPath("http://attacker.com")).toBe("/app");
  });

  it("rejects malicious javascript: and data: schemes", () => {
    expect(isValidNextPath("javascript:alert(1)")).toBe(false);
    expect(sanitizeNextPath("javascript:alert(1)")).toBe("/app");
    expect(isValidNextPath("data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==")).toBe(false);
    expect(sanitizeNextPath("data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==")).toBe("/app");
  });

  it("handles null, undefined, or empty values by falling back to /app", () => {
    expect(sanitizeNextPath(null)).toBe("/app");
    expect(sanitizeNextPath(undefined)).toBe("/app");
    expect(sanitizeNextPath("")).toBe("/app");
  });
});

describe("Password Reason Code Formatting (formatPasswordReason)", () => {
  it("formats too_short reason code", () => {
    const msg = formatPasswordReason("too_short");
    expect(msg).toContain("at least 12 characters");
  });

  it("formats too_long reason code", () => {
    const msg = formatPasswordReason("too_long");
    expect(msg).toContain("128 characters");
  });

  it("formats too_common reason code", () => {
    const msg = formatPasswordReason("too_common");
    expect(msg).toContain("easily guessed");
  });

  it("formats contains_email_or_name reason code", () => {
    const msg = formatPasswordReason("contains_email_or_name");
    expect(msg).toContain("must not contain your email address");
  });

  it("returns fallback for unknown reason codes", () => {
    const msg = formatPasswordReason("unknown_code");
    expect(msg).toBe("Password does not meet security requirements.");
  });
});
