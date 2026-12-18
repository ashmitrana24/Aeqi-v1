import { test, expect } from "@playwright/test";
import path from "path";

test.describe("Capture Ask Aeqi Screenshots", () => {
  test("Capture all required Ask states into docs/screenshots/", async ({ page }) => {
    const screenshotDir = path.resolve(__dirname, "../../docs/screenshots");

    // Authenticate
    await page.goto("/app");
    if (page.url().includes("/login")) {
      await page.getByLabel("Email address").fill("test_desktop@example.com");
      await page.getByLabel("Password", { exact: true }).fill("ValidPassword123!");
      await page.getByRole("button", { name: "Sign in" }).click();
      await page.waitForURL(/\/app/);
    }

    // Clean previous documents
    await page.evaluate(async () => {
      const match = document.cookie.match(/(?:^|;\s*)cg_csrf=([^;]+)/);
      const csrf = match ? decodeURIComponent(match[1]) : "";
      await fetch("/api/v1/documents?confirm=true", {
        method: "DELETE",
        headers: { "X-CSRF-Token": csrf, Origin: window.location.origin },
      });
    });

    await page.goto("/app");

    // Upload Clean Contract sample
    const cleanBtn = page.getByText("Clean Contract");
    await cleanBtn.scrollIntoViewIfNeeded();
    await cleanBtn.click();
    await page.waitForURL(/\/app\/documents\/.+/);
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 25000 });

    // Open Analysis pane on mobile viewports
    const initAnalysisBtn = page.getByRole("button", { name: "Analysis", exact: true });
    if (await initAnalysisBtn.isVisible()) {
      await initAnalysisBtn.click();
    }

    // Open Ask Aeqi tab
    const askTabTrigger = page.getByRole("tab", { name: /Ask Aeqi/i });
    await askTabTrigger.click();

    // Clear session storage to show consent dialog first
    await page.evaluate(() => {
      sessionStorage.clear();
    });
    await page.reload();
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 25000 });
    const reloadAnalysisBtn = page.getByRole("button", { name: "Analysis", exact: true });
    if (await reloadAnalysisBtn.isVisible()) {
      await reloadAnalysisBtn.click();
    }
    await page.getByRole("tab", { name: /Ask Aeqi/i }).click();

    // 1. Consent dialog open
    const consentDialog = page.getByRole("dialog");
    await expect(consentDialog).toBeVisible({ timeout: 5000 });
    await page.screenshot({
      path: path.join(screenshotDir, "ask-consent-dialog.png"),
      fullPage: true,
    });

    // Accept consent
    const acceptBtn = consentDialog.getByRole("button", { name: "Use anyway" });
    await acceptBtn.click();
    await expect(consentDialog).not.toBeVisible();

    // Wait for input ready
    const textarea = page.getByPlaceholder("Ask Aeqi a question about this contract...");
    await expect(textarea).toBeVisible({ timeout: 10000 });

    // 2. Desktop light empty state
    await page.screenshot({
      path: path.join(screenshotDir, "ask-desktop-light.png"),
      fullPage: true,
    });

    // 3. Desktop dark empty state
    const themeBtn = page.getByRole("button", { name: "Switch to dark mode" });
    if (await themeBtn.isVisible()) {
      await themeBtn.click();
      await page.waitForTimeout(500);
      await page.screenshot({
        path: path.join(screenshotDir, "ask-desktop-dark.png"),
        fullPage: true,
      });
      // Switch back to light
      const lightThemeBtn = page.getByRole("button", { name: "Switch to light mode" });
      if (await lightThemeBtn.isVisible()) {
        await lightThemeBtn.click();
        await page.waitForTimeout(500);
      }
    }

    // 4. 390px Mobile light empty state
    await page.setViewportSize({ width: 390, height: 844 });
    const analysisTabBtn = page.getByRole("button", { name: "Analysis", exact: true });
    if (await analysisTabBtn.isVisible()) {
      await analysisTabBtn.click();
    }
    await page.waitForTimeout(500);
    await page.screenshot({
      path: path.join(screenshotDir, "ask-mobile-light.png"),
      fullPage: true,
    });

    // Restore desktop viewport
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.waitForTimeout(500);

    // 5. Answer with citations & expanded sources drawer
    await page.route("**/api/v1/documents/*/ask*", async (route) => {
      const sseBody = [
        `event: metadata\ndata: {"conversation_id":"c1","message_id":"m1"}\n\n`,
        `event: citation\ndata: {"chunk_id":"ch_1","clause_id":"1","heading":"Governing Law","page":1,"text_snippet":"This Agreement shall be governed by the laws of England and Wales."}\n\n`,
        `event: citation\ndata: {"chunk_id":"ch_2","clause_id":"2","heading":"Dispute Resolution","page":1,"text_snippet":"Any dispute arising hereunder shall be referred to arbitration in London."}\n\n`,
        `event: delta\ndata: {"text":"According to [1] and [2], the agreement is governed by English law and arbitrated in London."}\n\n`,
        `event: done\ndata: {"verified":true,"unverified_reasons":[],"status":"answered"}\n\n`,
      ].join("");

      await route.fulfill({
        status: 200,
        headers: { "Content-Type": "text/event-stream" },
        body: sseBody,
      });
    });

    await textarea.fill("What is the governing law and dispute resolution?");
    await page.getByRole("button", { name: "Send question" }).click();
    await expect(page.getByRole("button", { name: "Send question" })).toBeVisible({ timeout: 15000 });

    const sources = page.locator("details summary:has-text('Sources')");
    if (await sources.isVisible()) {
      await sources.click();
    }
    await page.waitForTimeout(500);
    await page.screenshot({
      path: path.join(screenshotDir, "ask-answer-citations.png"),
      fullPage: true,
    });

    // 6. Amber Couldn't verify note
    await page.unroute("**/api/v1/documents/*/ask*");
    await page.route("**/api/v1/documents/*/ask*", async (route) => {
      const sseBody = [
        `event: metadata\ndata: {"conversation_id":"c1","message_id":"m2"}\n\n`,
        `event: delta\ndata: {"text":"The contract specifies payment strictly due within 30 days of receipt."}\n\n`,
        `event: done\ndata: {"verified":false,"unverified_reasons":["Quoted payment timeline is not grounded in source clauses."],"verification_kind":"answered","status":"answered"}\n\n`,
      ].join("");

      await route.fulfill({
        status: 200,
        headers: { "Content-Type": "text/event-stream" },
        body: sseBody,
      });
    });

    await textarea.fill("What are the payment terms?");
    await page.getByRole("button", { name: "Send question" }).click();
    await expect(page.getByRole("button", { name: "Send question" })).toBeVisible({ timeout: 15000 });
    const unverifiedBanner = page.getByRole("alert").filter({ hasText: "Couldn't verify" });
    await expect(unverifiedBanner).toBeVisible({ timeout: 10000 });
    await page.screenshot({
      path: path.join(screenshotDir, "ask-unverified-note.png"),
      fullPage: true,
    });

    // 7. Abstention answer
    await page.unroute("**/api/v1/documents/*/ask*");
    await page.route("**/api/v1/documents/*/ask*", async (route) => {
      const sseBody = [
        `event: metadata\ndata: {"conversation_id":"c1","message_id":"m3"}\n\n`,
        `event: delta\ndata: {"text":"I could not find any information regarding intellectual property indemnity in this contract."}\n\n`,
        `event: done\ndata: {"verified":true,"unverified_reasons":[],"verification_kind":"abstention","status":"answered"}\n\n`,
      ].join("");

      await route.fulfill({
        status: 200,
        headers: { "Content-Type": "text/event-stream" },
        body: sseBody,
      });
    });

    await textarea.fill("Does this contract include IP indemnification?");
    await page.getByRole("button", { name: "Send question" }).click();
    await expect(page.getByRole("button", { name: "Send question" })).toBeVisible({ timeout: 15000 });
    await page.screenshot({
      path: path.join(screenshotDir, "ask-abstention.png"),
      fullPage: true,
    });

    // 8. Search mode notice
    await page.unroute("**/api/v1/documents/*/ask*");
    await page.route("**/api/v1/documents/*/ask*", async (route) => {
      const sseBody = [
        `event: metadata\ndata: {"conversation_id":"c1","message_id":"m4"}\n\n`,
        `event: citation\ndata: {"chunk_id":"ch_1","clause_id":"1","heading":"Governing Law","page":1,"text_snippet":"This Agreement shall be governed by the laws of England and Wales."}\n\n`,
        `event: done\ndata: {"verified":false,"unverified_reasons":[],"status":"retrieve_only"}\n\n`,
      ].join("");

      await route.fulfill({
        status: 200,
        headers: { "Content-Type": "text/event-stream" },
        body: sseBody,
      });
    });

    await textarea.fill("Search for governing law");
    await page.getByRole("button", { name: "Send question" }).click();
    await expect(page.getByRole("button", { name: "Send question" })).toBeVisible({ timeout: 15000 });
    await expect(page.getByText("Search mode", { exact: true })).toBeVisible({ timeout: 10000 });
    await page.screenshot({
      path: path.join(screenshotDir, "ask-search-mode.png"),
      fullPage: true,
    });

    // 9. Hidden text and Masked PII notices
    await page.unroute("**/api/v1/documents/*/ask*");
    await page.route("**/api/v1/documents/*/ask*", async (route) => {
      const sseBody = [
        `event: metadata\ndata: {"conversation_id":"c1","message_id":"m5"}\n\n`,
        `event: delta\ndata: {"text":"Analysis completed with privacy sanitization."}\n\n`,
        `event: done\ndata: {"verified":true,"unverified_reasons":[],"hidden_text_excluded":true,"masked_count":3,"status":"answered"}\n\n`,
      ].join("");

      await route.fulfill({
        status: 200,
        headers: { "Content-Type": "text/event-stream" },
        body: sseBody,
      });
    });

    await textarea.fill("Check privacy and hidden text notices");
    await page.getByRole("button", { name: "Send question" }).click();
    await expect(page.getByRole("button", { name: "Send question" })).toBeVisible({ timeout: 15000 });
    await expect(page.getByText("Hidden text in this document was not sent to the assistant.")).toBeVisible();
    await expect(page.getByText("Personal identifiers were masked before sending.")).toBeVisible();
    await page.screenshot({
      path: path.join(screenshotDir, "ask-hidden-text.png"),
      fullPage: true,
    });
    await page.screenshot({
      path: path.join(screenshotDir, "ask-masked-pii.png"),
      fullPage: true,
    });
  });
});
