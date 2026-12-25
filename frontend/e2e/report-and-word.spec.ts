import { expect, test, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFileSync } from "fs";
import path from "path";

const FIXTURES = path.resolve(__dirname, "../../backend/tests/fixtures/synthetic");

async function signInWithEmptyAccount(page: Page, project: string) {
  await page.goto("/login");
  await page.getByLabel("Email address").fill(project === "mobile-chrome" ? "test_mobile@example.com" : "test_desktop@example.com");
  await page.getByLabel("Password", { exact: true }).fill("ValidPassword123!");
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/app/);
  await page.evaluate(async () => {
    const match = document.cookie.match(/(?:^|;\s*)cg_csrf=([^;]+)/);
    await fetch("/api/v1/documents?confirm=true", {
      method: "DELETE",
      headers: { "X-CSRF-Token": match ? decodeURIComponent(match[1]) : "" },
    });
  });
  await page.goto("/app");
}

async function uploadAndOpen(page: Page, file: string) {
  await page.locator('input[type="file"]').first().setInputFiles(path.join(FIXTURES, file));
  await page.waitForURL(/\/app\/documents\//);
  await expect(page.getByText("Integrity score", { exact: true })).toBeVisible({ timeout: 45_000 });
}

async function downloadReport(page: Page, saveAs: string) {
  const waiting = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download report as PDF" }).click();
  const download = await waiting;
  await download.saveAs(saveAs);
  return { name: download.suggestedFilename(), bytes: readFileSync(saveAs) };
}

test("the report button downloads a PDF", async ({ page }, testInfo) => {
  await signInWithEmptyAccount(page, testInfo.project.name);
  await uploadAndOpen(page, "risky_terms.pdf");
  const url = page.url();
  const report = await downloadReport(page, testInfo.outputPath("report.pdf"));
  expect(report.name).toBe("Aeqi report - risky_terms.pdf");
  expect(report.bytes.subarray(0, 5).toString()).toBe("%PDF-");
  expect(page.url()).toBe(url);

  const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();
  expect(axe.violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
  await page.screenshot({ path: testInfo.outputPath("report-button.png") });
});

test("a Word contract is converted, reviewed and reported", async ({ page }, testInfo) => {
  await signInWithEmptyAccount(page, testInfo.project.name);
  await uploadAndOpen(page, "word_contract.docx");
  // The converted PDF is shown, so the page canvas exists.
  await expect(page.locator("canvas").first()).toBeVisible({ timeout: 20_000 });
  await page.screenshot({ path: testInfo.outputPath("word-pdf.png") });

  const analysis = page.getByRole("button", { name: "Analysis", exact: true });
  if (await analysis.isVisible()) await analysis.click();
  await expect(page.getByText("Unaccepted tracked changes").first()).toBeVisible();
  await expect(page.getByText("Hidden or invisible text detected").first()).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath("word-findings.png"), fullPage: true });

  const report = await downloadReport(page, testInfo.outputPath("word-report.pdf"));
  expect(report.name).toBe("Aeqi report - word_contract.pdf");
});

test("a Word file with macros is refused with a clear message", async ({ page }, testInfo) => {
  await signInWithEmptyAccount(page, testInfo.project.name);
  await page.locator('input[type="file"]').first().setInputFiles(path.join(FIXTURES, "word_with_macros.docx"));
  await expect(page.getByText(/contains macros/).first()).toBeVisible();
  await expect(page).toHaveURL(/\/app$/);
});
