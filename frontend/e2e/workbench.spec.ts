import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "path";

test.describe("Aeqi Workbench E2E & Visual Verification", () => {
  test.beforeEach(async ({ page }, testInfo) => {
    const userEmail = testInfo.project.name === "mobile-chrome" ? "test_mobile@example.com" : "test_desktop@example.com";
    page.on("console", (msg) => console.log("BROWSER LOG:", msg.type(), msg.text()));
    page.on("pageerror", (err) => console.log("BROWSER ERROR:", err.message));
    page.on("request", (req) => console.log("REQ:", req.method(), req.url()));
    page.on("response", (res) => console.log("RES:", res.status(), res.url()));
    // Authenticate and open /app
    await page.goto("/app");
    if (page.url().includes("/login")) {
      await page.getByLabel("Email address").fill(userEmail);
      await page.getByLabel("Password", { exact: true }).fill("ValidPassword123!");
      await page.getByRole("button", { name: "Sign in" }).click();
      await page.waitForURL(/\/app/);
    }
    // Ensure clean document state via direct fetch
    await page.evaluate(async () => {
      const match = document.cookie.match(/(?:^|;\s*)cg_csrf=([^;]+)/);
      const csrf = match ? decodeURIComponent(match[1]) : "";
      await fetch("/api/v1/documents?confirm=true", {
        method: "DELETE",
        headers: {
          "X-CSRF-Token": csrf,
          "Origin": window.location.origin,
        },
      });
    });
    await page.goto("/app");
  });

  test("Home screen accessibility and visual presentation", async ({ page }) => {
    // Verify the logo (an SVG wordmark, named for assistive tech) links home
    await expect(page.getByRole("link", { name: /Aeqi workbench home/ })).toBeVisible();
    await expect(
      page.getByRole("heading", {
        name: "Review contracts for tampering, contradictions and key terms",
      })
    ).toBeVisible();

    // Verify sample cards are displayed
    await expect(page.getByText("Clean Contract")).toBeVisible();
    await expect(page.getByText("Amount & Date Discrepancy")).toBeVisible();
    await expect(page.getByText("Edited PDF Contract")).toBeVisible();

    // Run Axe accessibility check (0 serious violations)
    const axeResults = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa"])
      .disableRules(["color-contrast"]) // evaluate separately
      .analyze();

    const seriousViolations = axeResults.violations.filter(
      (v) => v.impact === "serious" || v.impact === "critical"
    );
    expect(seriousViolations).toEqual([]);
  });

  test("End-to-end sample workflows: clean, discrepancy, and edited contracts", async ({
    page,
  }) => {
    // 1. Upload Clean Sample
    const cleanBtn = page.getByText("Clean Contract");
    await cleanBtn.scrollIntoViewIfNeeded();
    await cleanBtn.click();

    // Wait for redirection to document report
    await page.waitForURL(/\/app\/documents\/.+/);

    // Wait for processing to complete and summary card to appear
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 25000 });
    await expect(page.getByTestId("risk-badge")).toContainText("LOW");

    // Return to workbench home
    await page.goto("/app");

    // 2. Upload Amount & Date Discrepancy Sample
    const discBtn = page.getByText("Amount & Date Discrepancy");
    await discBtn.scrollIntoViewIfNeeded();
    await discBtn.click();
    await page.waitForURL(/\/app\/documents\/.+/);

    // Wait for analysis completion
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 25000 });

    // Assert band is at least Medium or High
    const badgeText = await page.getByTestId("risk-badge").textContent();
    expect(badgeText?.includes("MEDIUM") || badgeText?.includes("HIGH")).toBe(true);

    // 3. Highlight selection and bounding box verification
    const analysisTabBtn = page.getByRole("button", { name: "Analysis", exact: true });
    if (await analysisTabBtn.isVisible()) {
      await analysisTabBtn.click();
    }

    // Assert item-specific titles exist for discrepancy findings
    await expect(
      page.getByText("Fee: figure and words disagree").first()
    ).toBeVisible();

    const findingCard = page.locator('[data-testid="finding-card"]').first();
    await findingCard.click();

    // Assert highlight exists in the PDF viewer
    const highlight = page.locator('[data-testid="finding-highlight"]').first();
    await expect(highlight).toBeVisible({ timeout: 10000 });

    const highlightBox = await highlight.boundingBox();
    expect(highlightBox).not.toBeNull();
    if (highlightBox) {
      expect(highlightBox.width).toBeGreaterThan(0);
      expect(highlightBox.height).toBeGreaterThan(0);
    }

    // 4. Toggle feedback, reload, and verify persistence
    if (await analysisTabBtn.isVisible()) {
      await analysisTabBtn.click();
    }

    const confirmButton = page.getByRole("button", { name: "Confirm issue" }).first();
    const isAlreadyConfirmed = await page
      .getByText("Issue confirmed", { exact: false })
      .first()
      .isVisible()
      .catch(() => false);
    if (isAlreadyConfirmed) {
      await Promise.all([
        page.waitForResponse((res) => res.url().includes("/feedback") && res.status() === 204),
        confirmButton.click(),
      ]);
      await page.waitForTimeout(300);
    }

    await Promise.all([
      page.waitForResponse((res) => res.url().includes("/feedback") && res.status() === 200),
      confirmButton.click(),
    ]);

    // Verify status indicator or toast
    await expect(page.getByText("Confirmed", { exact: false }).first()).toBeVisible();

    // Reload page and assert confirmed verdict persists
    await page.reload();
    await page.waitForLoadState("networkidle");
    const reloadAnalysisBtn = page.getByRole("button", { name: "Analysis", exact: true });
    if (await reloadAnalysisBtn.isVisible()) {
      await reloadAnalysisBtn.click();
    }
    await expect(page.getByText("Issue confirmed", { exact: false }).first()).toBeVisible({
      timeout: 15000,
    });

    // Return to workbench home
    await page.goto("/app");

    // 5. Test Duplicate PDF Upload Handling
    const dupBtn = page.getByText("Amount & Date Discrepancy");
    await dupBtn.scrollIntoViewIfNeeded();
    await dupBtn.click();
    // Re-uploading an identical file triggers deduplicated: true
    // Assert user-friendly notice and link are rendered
    await expect(page.getByText("You already uploaded this file").first()).toBeVisible({ timeout: 10000 });
    const viewDocLink = page.getByRole("link", { name: /view existing document/i }).first();
    await expect(viewDocLink).toBeVisible();
    await viewDocLink.click();
    await page.waitForURL(/\/app\/documents\/.+/);

    // Return to workbench home
    await page.goto("/app");

    // 6. Upload Edited PDF Sample
    const editBtn = page.getByText("Edited PDF Contract");
    await editBtn.scrollIntoViewIfNeeded();
    await editBtn.click();
    await page.waitForURL(/\/app\/documents\/.+/);
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 45000 });

    // Assert High band and revision / edit finding
    await expect(page.getByTestId("risk-badge")).toContainText("HIGH");
    await expect(
      page.getByText("Post-creation revision or alteration").first()
    ).toBeVisible();

    // 7. Delete document workflow
    await page.getByRole("button", { name: /Delete/i }).first().click();
    await expect(page.getByText("Delete document")).toBeVisible();
    await Promise.all([
      page.waitForResponse((res) => res.request().method() === "DELETE" && res.status() === 204),
      page.getByTestId("confirm-delete-btn").click(),
    ]);

    // Assert returned to workbench home
    await expect(page).toHaveURL("/app");
  });

  test("Item-specific finding titles on demo contract", async ({ page }) => {
    await page.goto("/app");
    const errorsFixturePath = path.resolve(
      __dirname,
      "../../backend/tests/fixtures/compare/software_services_agreement_india_errors.pdf"
    );
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(errorsFixturePath);
    await page.waitForURL(/\/app\/documents\/.+/);
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 35000 });

    // Verify the "Start with" list of primary review items at top of page
    await expect(page.getByText("Start with", { exact: true })).toBeVisible();
    const topMonthly = page.locator("button", { hasText: "Monthly retainer: figure and words disagree" });
    const topGst = page.locator("button", { hasText: "GST: percentage calculation mismatch" });
    await expect(topMonthly.first()).toBeVisible();
    await expect(topGst.first()).toBeVisible();

    const analysisTabBtn = page.getByRole("button", { name: "Analysis", exact: true });
    if (await analysisTabBtn.isVisible()) {
      await analysisTabBtn.click();
    }

    // Verify cards display the exact same item-specific titles
    await expect(
      page.getByText("Project Fee: figure and words disagree").first()
    ).toBeVisible();
    await expect(
      page.getByText("Monthly retainer: figure and words disagree").first()
    ).toBeVisible();
    await expect(
      page.getByText("GST: percentage calculation mismatch").first()
    ).toBeVisible();
    await expect(
      page.getByText("Milestone sequence: out of order").first()
    ).toBeVisible();

    // Verify milestone finding description is item-specific
    await expect(
      page.getByText("Milestone 2 is due before Milestone 1").first()
    ).toBeVisible();
  });
});
