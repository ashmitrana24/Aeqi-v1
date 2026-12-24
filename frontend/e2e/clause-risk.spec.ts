import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "path";

const CONTRACT = path.resolve(__dirname, "../../backend/tests/fixtures/synthetic/risky_terms.pdf");

test("clause risk tab shows terms apart from the integrity score", async ({ page }, testInfo) => {
  await page.goto("/login");
  await page.getByLabel("Email address").fill(testInfo.project.name === "mobile-chrome" ? "test_mobile@example.com" : "test_desktop@example.com");
  await page.getByLabel("Password", { exact: true }).fill("ValidPassword123!");
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/app/);

  // Start from an empty test account, or the upload is refused as a duplicate.
  await page.evaluate(async () => {
    const match = document.cookie.match(/(?:^|;\s*)cg_csrf=([^;]+)/);
    await fetch("/api/v1/documents?confirm=true", {
      method: "DELETE",
      headers: { "X-CSRF-Token": match ? decodeURIComponent(match[1]) : "" },
    });
  });
  await page.goto("/app");

  await page.locator('input[type="file"]').first().setInputFiles(CONTRACT);
  await page.waitForURL(/\/app\/documents\//);
  await expect(page.getByText("Integrity score", { exact: true })).toBeVisible({ timeout: 45_000 });

  const analysis = page.getByRole("button", { name: "Analysis", exact: true });
  if (await analysis.isVisible()) await analysis.click();
  await page.getByRole("tab", { name: /Clause risk/ }).click();
  if (testInfo.project.name === "desktop-chrome") {
    await expect(page.getByRole("tab", { name: "Ask Aeqi" })).toBeInViewport({ ratio: 1 });
  }
  const panel = page.getByRole("tabpanel", { name: /Clause risk/ });
  await expect(panel.getByText(/not legal advice/)).toBeVisible();
  await expect(panel.getByText("Only one party gives an indemnity")).toBeVisible();
  await expect(panel.getByRole("region", { name: "Possible, check manually" })).toBeVisible();
  await expect(panel.getByLabel(/Clause risk score \d+ out of 100/)).toBeVisible();

  const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();
  expect(axe.violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);

  await page.screenshot({ path: testInfo.outputPath("clause-risk-light.png"), fullPage: true });
  await page.evaluate(() => document.documentElement.classList.add("dark"));
  await page.screenshot({ path: testInfo.outputPath("clause-risk-dark.png"), fullPage: true });

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});
