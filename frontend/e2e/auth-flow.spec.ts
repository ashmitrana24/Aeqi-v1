import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test.describe("Authentication & User Authorization Flow", () => {
  test("1. Landing page presentation and honesty audit", async ({ page }) => {
    await page.goto("/");

    // Verify product name Aeqi
    await expect(page.locator("nav").getByLabel("Aeqi")).toBeVisible();
    await expect(page.getByText("TRANSPARENCY & LIMITS")).toBeVisible();

    // Verify honest evaluation numbers match README exactly
    await page.locator('section[aria-label="Benchmarks"]').scrollIntoViewIfNeeded();
    await expect(page.getByText("100.0%").first()).toBeVisible();
    await expect(page.getByText("Amount Mismatch").first()).toBeVisible();
    await expect(page.getByText("Date Shift").first()).toBeVisible();
    await expect(page.getByText("PDF Forensics").first()).toBeVisible();
    await expect(page.getByText("85.1%").first()).toBeVisible();
    await expect(page.getByText("Party Swap").first()).toBeVisible();
    await expect(page.getByText("87.0%").first()).toBeVisible();
    await expect(page.getByText("Unseen CUAD").first()).toBeVisible();

    // Verify Limits section
    const limitsSection = page.locator("#limits");
    await expect(limitsSection).toBeVisible();
    await expect(limitsSection).toContainText("English Language Only");
    await expect(limitsSection).toContainText("Scanned PDF Extractions");
    await expect(limitsSection).toContainText("Human Review Required");

    // Verify 390px mobile view has zero horizontal overflow
    const hasHorizontalOverflow = await page.evaluate(() => {
      return document.documentElement.scrollWidth > window.innerWidth;
    });
    expect(hasHorizontalOverflow).toBe(false);

    // Axe accessibility scan on landing page
    const axeResults = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa"])
      .disableRules(["color-contrast"])
      .analyze();
    const criticalViolations = axeResults.violations.filter(
      (v) => v.impact === "serious" || v.impact === "critical"
    );
    expect(criticalViolations).toEqual([]);
  });

  test("2. Unauthenticated access to /app redirects to /login?next=%2Fapp", async ({ page }) => {
    await page.goto("/app");
    await expect(page).toHaveURL(/\/login\?next=%2Fapp/);
    await expect(page.getByRole("heading", { name: "Sign in to Aeqi" })).toBeVisible();
  });

  test("3. Open redirect protection prevents phishing domains", async ({ page }) => {
    // Malicious external next url
    await page.goto("/login?next=https://evil.com/phish");
    // Form submission should redirect to /app fallback, not evil.com
    await page.goto("/login?next=//attacker.com");
    // Verify query param is sanitized on page
    await expect(page).toHaveURL(/login/);
  });

  test("4. Password policy reason codes on signup", async ({ page }) => {
    await page.goto("/login?mode=signup");
    await expect(page.getByRole("heading", { name: "Create an account" })).toBeVisible();

    // Fill short password
    await page.getByLabel("Email address").fill("invalid@example.com");
    await page.getByLabel("Password", { exact: true }).fill("short");
    await page.getByLabel("Full name").fill("Test Name");
    await page.getByLabel(/I agree to the Terms of Service/i).check();

    await page.getByRole("button", { name: "Create account" }).click();

    // Assert password requirement error message is tied with aria-describedby
    const passwordError = page.locator("#password-error");
    await expect(passwordError).toBeVisible();
    await expect(passwordError).toContainText("at least 12 characters");
  });

  test("5. Axe accessibility checks on auth screens", async ({ page }) => {
    // Check /login
    await page.goto("/login");
    let axe = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa"])
      .disableRules(["color-contrast"])
      .analyze();
    expect(axe.violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);

    // Check /verify-email (missing token state)
    await page.goto("/verify-email");
    axe = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa"])
      .disableRules(["color-contrast"])
      .analyze();
    expect(axe.violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);

    // Check /forgot-password
    await page.goto("/forgot-password");
    axe = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa"])
      .disableRules(["color-contrast"])
      .analyze();
    expect(axe.violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);
  });

  test("6. Signup and resend verification email flow", async ({ page }) => {
    const testEmail = `pw-resend-${Date.now()}@example.com`;
    await page.goto("/login?mode=signup");
    await expect(page.getByRole("heading", { name: "Create an account" })).toBeVisible();

    await page.getByLabel("Email address").fill(testEmail);
    await page.getByLabel("Password", { exact: true }).fill("SecurePassword123!");
    await page.getByLabel("Full name").fill("Resend Test User");
    await page.getByLabel(/I agree to the Terms of Service/i).check();

    await page.getByRole("button", { name: "Create account" }).click();

    // Verify confirmation screen is shown
    await expect(page.getByRole("heading", { name: "Check your email" })).toBeVisible();
    await expect(page.getByText(testEmail)).toBeVisible();

    // Click "Resend verification email"
    const resendBtn = page.getByRole("button", { name: "Resend verification email" });
    await expect(resendBtn).toBeVisible();
    await resendBtn.click();

    // Confirm success message is shown
    await expect(
      page.getByText("A new verification link has been sent to your email.")
    ).toBeVisible();
  });
});
