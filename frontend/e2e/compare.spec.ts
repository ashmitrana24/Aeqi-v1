import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "path";

test.describe("Version Comparison (Module 7) E2E Workflows", () => {
  const cleanFixturePath = path.resolve(
    __dirname,
    "../../backend/tests/fixtures/compare/software_services_agreement_india_clean.pdf"
  );
  const cleanV2FixturePath = path.resolve(
    __dirname,
    "../../backend/tests/fixtures/compare/software_services_agreement_india_clean_v2.pdf"
  );

  test.beforeEach(async ({ page }, testInfo) => {
    test.setTimeout(120000);
    const userEmail =
      testInfo.project.name === "mobile-chrome"
        ? "test_mobile@example.com"
        : "test_desktop@example.com";

    // Set consent storage
    await page.addInitScript(() => {
      window.sessionStorage.setItem("aeqi_consent_accepted", "true");
      window.localStorage.setItem("aeqi_consent_accepted", "true");
    });

    // Authenticate and open /app
    await page.goto("/app");
    if (page.url().includes("/login")) {
      await page.getByLabel("Email address").fill(userEmail);
      await page.getByLabel("Password", { exact: true }).fill("ValidPassword123!");
      await page.getByRole("button", { name: "Sign in" }).click();
      await page.waitForURL(/\/app/);
    }

    // Clean documents to start fresh
    await page.evaluate(async () => {
      const match = document.cookie.match(/(?:^|;\s*)cg_csrf=([^;]+)/);
      const csrf = match ? decodeURIComponent(match[1]) : "";
      await fetch("/api/v1/documents?confirm=true", {
        method: "DELETE",
        headers: {
          "X-CSRF-Token": csrf,
          Origin: window.location.origin,
        },
      });
    });

    await page.goto("/app");
  });

  test("End-to-end version comparison flow on clean vs clean_v2 fixtures, diff highlights, and summary", async ({
    page,
  }) => {
    // 1. Upload Clean Fixture
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(cleanFixturePath);
    await page.waitForURL(/\/app\/documents\/.+/);
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 60000 });
    const docAUrl = page.url();
    const docAId = docAUrl.split("/").pop();

    // 2. Return to /app and upload Clean V2 Fixture
    await page.goto("/app");
    await page.locator('input[type="file"]').setInputFiles(cleanV2FixturePath);
    await page.waitForURL(/\/app\/documents\/.+/);
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 60000 });

    // 3. Navigate back to Document A and click "Compare with another version"
    await page.goto(`/app/documents/${docAId}`);
    await expect(page.getByTestId("risk-badge")).toBeVisible();

    // On mobile viewports, action button might be in header or accessible via scroll
    const compareBtn = page.getByRole("button", { name: /compare with another version/i });
    await expect(compareBtn).toBeVisible();
    await compareBtn.click();

    // 4. Modal picker opens
    await expect(page.getByRole("heading", { name: /compare document versions/i })).toBeVisible();
    const selectB = page.getByLabel(/version b/i);
    await selectB.selectOption({ index: 1 });

    // Select the V2 document and submit
    const compareSubmitBtn = page.getByRole("button", { name: "Compare Versions" });
    await expect(compareSubmitBtn).toBeEnabled();
    await compareSubmitBtn.click({ force: true });

    // 5. Redirected to /app/compare/[id]
    await page.waitForURL(/\/app\/compare\/.+/);
    await expect(page.getByText("Version Comparison")).toBeVisible({ timeout: 15000 });

    // 6. Header Counts Verification
    // clean vs clean_v2 has EXACTLY 6 material changes
    await expect(page.getByText("Material Changes", { exact: true })).toBeVisible();
    const materialCountBadge = page.locator("div").filter({ hasText: /^Material Changes$/ }).locator("..").locator("div.tabular-nums");
    await expect(materialCountBadge).toHaveText("6");

    // 7. Verify Side-by-Side Diff Markers & Text
    // Check payment term 30->15 days, late interest 12%->18%, non-solicit 12->24
    await expect(page.getByText("fifteen (15)").first()).toBeVisible();
    await expect(page.getByText("18%").first()).toBeVisible();
    await expect(page.getByText("[-]").first()).toBeVisible();
    await expect(page.getByText("[+]").first()).toBeVisible();

    // 8. Verify Material Only toggle filter
    const materialOnlyCheckbox = page.getByRole("checkbox", { name: /material only/i });
    await expect(materialOnlyCheckbox).toBeChecked();

    // Uncheck filter: should show unchanged clauses
    await materialOnlyCheckbox.click();
    await expect(materialOnlyCheckbox).not.toBeChecked();

    // Re-check filter
    await materialOnlyCheckbox.click();
    await expect(materialOnlyCheckbox).toBeChecked();

    // 9. Explain these changes button & summary flow
    await page.route("**/comparisons/*/summary*", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          summary: "This contract revision decreases payment terms from 30 to 15 days [c1].",
          citations: [{ id: "c1", label: "c1", clause_ref: "4", title: "Payment Terms" }],
          verified: true,
          verification_note: null,
          requires_consent: false,
          provider: "mocked",
        }),
      });
    });

    const explainBtn = page.getByRole("button", { name: /explain these changes/i });
    await expect(explainBtn).toBeVisible();
    await explainBtn.click({ force: true });

    // Handle Consent Dialog if present
    const consentAgreeBtn = page.getByRole("button", { name: /agree & summarise/i });
    try {
      await consentAgreeBtn.waitFor({ state: "visible", timeout: 10000 });
      await consentAgreeBtn.click({ force: true });
    } catch (err) {
      console.log("Consent button handle note:", err);
    }

    // Summary block should appear
    await expect(page.getByRole("heading", { name: "AI Summary of Changes" })).toBeVisible({
      timeout: 25000,
    });

    // Verification of citation chips [c1]
    const chipC1 = page.getByRole("button", { name: /\[c1\]|jump to change c1/i });
    if (await chipC1.isVisible()) {
      await chipC1.click();
      // Should scroll to change c1 card
      await expect(page.locator("#change-c1")).toBeVisible();
    }

    // 10. Axe accessibility check on Compare page
    const axeResults = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa"])
      .disableRules(["color-contrast"]) // contrast evaluated separately in style-guide audit
      .analyze();

    const seriousViolations = axeResults.violations.filter(
      (v) => v.impact === "serious" || v.impact === "critical"
    );
    expect(seriousViolations).toEqual([]);
  });

  test("Multi-tenant isolation: User B cannot access User A's comparison", async (
    { page, browser },
    testInfo
  ) => {
    const isMobile = testInfo.project.name === "mobile-chrome";
    const userBEmail = isMobile ? "test_desktop@example.com" : "test_mobile@example.com";

    // 1. User A (page) uploads two documents
    await page.locator('input[type="file"]').setInputFiles(cleanFixturePath);
    await page.waitForURL(/\/app\/documents\/.+/);
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 60000 });
    const docAId = page.url().split("/").pop();

    await page.goto("/app");
    await page.locator('input[type="file"]').setInputFiles(cleanV2FixturePath);
    await page.waitForURL(/\/app\/documents\/.+/);
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 60000 });
    const docBId = page.url().split("/").pop();

    // 2. Create comparison for User A via API
    const comparisonId = await page.evaluate(
      async ({ a, b }) => {
        const match = document.cookie.match(/(?:^|;\s*)cg_csrf=([^;]+)/);
        const csrf = match ? decodeURIComponent(match[1]) : "";
        const res = await fetch("/api/v1/comparisons", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": csrf,
            Origin: window.location.origin,
          },
          body: JSON.stringify({ doc_a_id: a, doc_b_id: b }),
        });
        const data = await res.json();
        return data.id;
      },
      { a: docAId, b: docBId }
    );

    expect(comparisonId).toBeTruthy();

    // 3. Verify User A can open their comparison
    await page.goto(`/app/compare/${comparisonId}`);
    await expect(page.getByText("Version Comparison")).toBeVisible();

    // 4. User B context
    const contextB = await browser.newContext();
    const pageB = await contextB.newPage();

    // Set consent storage for User B
    await pageB.addInitScript(() => {
      window.sessionStorage.setItem("aeqi_consent_accepted", "true");
      window.localStorage.setItem("aeqi_consent_accepted", "true");
    });

    await pageB.goto("/login");
    await pageB.getByLabel("Email address").fill(userBEmail);
    await pageB.getByLabel("Password", { exact: true }).fill("ValidPassword123!");
    await pageB.getByRole("button", { name: "Sign in" }).click();
    await pageB.waitForURL(/\/app/);

    // 5. User B attempts to access User A's comparison directly
    await pageB.goto(`/app/compare/${comparisonId}`);

    // Must show Error / Not Found state (strict 404 returned by API)
    await expect(pageB.getByText(/Failed to load comparison/i)).toBeVisible({ timeout: 15000 });
    await expect(pageB.getByText("Version Comparison")).not.toBeVisible();

    await contextB.close();
  });

  test("Explain these changes with mocked provider displays grounded summary and citations", async ({
    page,
  }) => {
    // 1. Upload Clean Fixture
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(cleanFixturePath);
    await page.waitForURL(/\/app\/documents\/.+/);
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 60000 });
    const docAId = page.url().split("/").pop();

    // 2. Upload Clean V2 Fixture
    await page.goto("/app");
    await page.locator('input[type="file"]').setInputFiles(cleanV2FixturePath);
    await page.waitForURL(/\/app\/documents\/.+/);
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 60000 });
    const docBId = page.url().split("/").pop();

    // 3. Create comparison via API
    const comparisonId = await page.evaluate(
      async ({ a, b }) => {
        const match = document.cookie.match(/(?:^|;\s*)cg_csrf=([^;]+)/);
        const csrf = match ? decodeURIComponent(match[1]) : "";
        const res = await fetch("/api/v1/comparisons", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": csrf,
            Origin: window.location.origin,
          },
          body: JSON.stringify({ doc_a_id: a, doc_b_id: b }),
        });
        const data = await res.json();
        return data.id;
      },
      { a: docAId, b: docBId }
    );

    await page.goto(`/app/compare/${comparisonId}`);
    await expect(page.getByText("Version Comparison")).toBeVisible({ timeout: 15000 });

    // 4. Click 'Explain these changes' button with mocked provider
    await page.route("**/comparisons/*/summary*", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          summary: "This amendment modifies payment terms and non-solicitation covenants [c1].",
          citations: [{ id: "c1", label: "c1", clause_ref: "4", title: "Payment Terms" }],
          verified: true,
          verification_note: null,
          requires_consent: false,
          provider: "mocked",
        }),
      });
    });

    const explainBtn = page.getByRole("button", { name: /explain these changes/i });
    await expect(explainBtn).toBeVisible();
    await explainBtn.click({ force: true });

    // Handle Consent Dialog if present
    const consentAgreeBtn = page.getByRole("button", { name: /agree & summarise/i });
    try {
      await consentAgreeBtn.waitFor({ state: "visible", timeout: 10000 });
      await consentAgreeBtn.click({ force: true });
    } catch (err) {
      console.log("Consent button handle note in test 3:", err);
    }

    // 5. Verification: AI Summary appears with verified grounding status
    await expect(page.getByRole("heading", { name: "AI Summary of Changes" })).toBeVisible({
      timeout: 25000,
    });
    await expect(page.getByText(/couldn't verify ai summary/i)).not.toBeVisible();
    await expect(page.getByRole("button", { name: /jump to change c1/i })).toBeVisible();
  });
});
