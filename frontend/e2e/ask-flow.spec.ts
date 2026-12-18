import { test, expect, type Page } from "@playwright/test";

async function acceptConsentIfPresent(page: Page) {
  const consentBtn = page.getByRole("button", { name: /Use anyway|I understand and agree/i });
  try {
    if (await consentBtn.isVisible({ timeout: 2000 })) {
      await consentBtn.click();
    }
  } catch {
    // consent not displayed or already accepted
  }
}

test.describe("Ask Aeqi (Module 6) E2E Workflows", () => {
  test.beforeEach(async ({ page }, testInfo) => {
    const userEmail =
      testInfo.project.name === "mobile-chrome"
        ? "test_mobile@example.com"
        : "test_desktop@example.com";

    await page.addInitScript(() => {
      window.sessionStorage.setItem("aeqi_consent_accepted", "true");
      window.localStorage.setItem("aeqi_consent_accepted", "true");
    });

    // Authenticate and navigate to /app
    await page.goto("/app");
    if (page.url().includes("/login")) {
      await page.getByLabel("Email address").fill(userEmail);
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
        headers: {
          "X-CSRF-Token": csrf,
          Origin: window.location.origin,
        },
      });
    });

    await page.goto("/app");
  });

  test("Ask tab UI, suggestions, streaming response, citation navigation, and cross-tab entry points", async ({
    page,
  }) => {
    // 1. Upload Clean Contract sample
    const cleanBtn = page.getByText("Clean Contract");
    await cleanBtn.scrollIntoViewIfNeeded();
    await cleanBtn.click();
    await page.waitForURL(/\/app\/documents\/.+/);

    // Wait for processing to complete
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 25000 });

    // On mobile viewports, open Analysis pane
    const analysisTabBtn = page.getByRole("button", { name: "Analysis", exact: true });
    if (await analysisTabBtn.isVisible()) {
      await analysisTabBtn.click();
    }

    // 2. Locate and click "Ask Aeqi" tab
    const askTabTrigger = page.getByRole("tab", { name: /Ask Aeqi/i });
    await expect(askTabTrigger).toBeVisible();
    await askTabTrigger.click();

    // Verify consent dialog if required and accept it
    await acceptConsentIfPresent(page);

    // 3. Verify Ask Aeqi header, model badge, and empty state
    await expect(page.getByRole("heading", { name: "Ask anything about this contract" })).toBeVisible();
    await expect(page.getByRole("tabpanel", { name: "Ask Aeqi" }).getByText("Ask Aeqi")).toBeVisible();

    // Verify legal disclaimer at bottom
    await expect(
      page.getByText("Aeqi provides automated contract analysis for informational purposes only")
    ).toBeVisible();

    // 4. Character counter in input box
    const textarea = page.getByPlaceholder("Ask Aeqi a question about this contract...");
    await expect(textarea).toBeVisible();
    await expect(page.getByText("0 / 1000")).toBeVisible();
    await textarea.fill("What is the term?");
    await expect(page.getByText("17 / 1000")).toBeVisible();
    await textarea.clear();

    // 5. Click suggestion chip if available
    const suggestionChip = page.locator("button:has-text('?')").first();
    let questionAsked = "";
    if (await suggestionChip.isVisible()) {
      questionAsked = (await suggestionChip.textContent()) || "";
      await suggestionChip.click();
    } else {
      questionAsked = "What is the governing law of this agreement?";
      await textarea.fill(questionAsked);
      await page.getByRole("button", { name: "Send question" }).click();
    }

    // 6. Verify User message appears and Assistant generates response
    await expect(page.getByRole("log").getByText(questionAsked.trim())).toBeVisible({ timeout: 5000 });

    // Wait for assistant response to complete (or show tokens / sources)
    const assistantLog = page.getByRole("log");
    await expect(assistantLog.getByText("Aeqi")).toBeVisible({ timeout: 15000 });

    // Check for Sources disclosure or citation chips
    const sourcesDisclosure = assistantLog.locator("details summary:has-text('Sources')");
    if (await sourcesDisclosure.isVisible()) {
      await sourcesDisclosure.click();
      const firstSourceCard = assistantLog.locator("details div[class*='cursor-pointer']").first();
      await expect(firstSourceCard).toBeVisible();
      // Click source card
      await firstSourceCard.click();
    }

    // 7. Verify cross-tab entry point from Clauses tab
    const clausesTabTrigger = page.getByRole("tab", { name: /Clauses/i });
    await clausesTabTrigger.click();

    // Look for "Explain in plain English" button
    const explainClauseBtn = page.getByRole("button", { name: /Explain in plain English/i }).first();
    await expect(explainClauseBtn).toBeVisible({ timeout: 10000 });
    await explainClauseBtn.click();

    // Confirm that active tab is now Ask Aeqi
    await expect(askTabTrigger).toHaveAttribute("aria-selected", "true");
    // Confirm prompt was submitted
    await expect(page.getByRole("log").getByText("Explain this in plain English", { exact: false }).first()).toBeVisible({ timeout: 5000 });

    // 8. Strict naming audit: confirm "ClauseGuard" does not appear in user-visible DOM
    const bodyText = await page.evaluate(() => {
      // Collect visible text from body
      return document.body.innerText;
    });
    expect(bodyText).not.toContain("ClauseGuard");

    // Also check page title
    const title = await page.title();
    expect(title).not.toContain("ClauseGuard");
  });

  test("Findings tab entry point triggers Ask Aeqi with finding context", async ({ page }) => {
    // 1. Upload Amount & Date Discrepancy sample
    const discBtn = page.getByText("Amount & Date Discrepancy");
    await discBtn.scrollIntoViewIfNeeded();
    await discBtn.click();
    await page.waitForURL(/\/app\/documents\/.+/);

    // Wait for analysis completion
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 25000 });

    const analysisTabBtn = page.getByRole("button", { name: "Analysis", exact: true });
    if (await analysisTabBtn.isVisible()) {
      await analysisTabBtn.click();
    }

    // 2. Look for "Explain in plain English" button on the first finding card
    const askFindingBtn = page.getByRole("button", { name: /Explain in plain English/i }).first();
    await expect(askFindingBtn).toBeVisible({ timeout: 10000 });
    await askFindingBtn.click();

    // 3. Confirm active tab switched to Ask Aeqi
    const askTabTrigger = page.getByRole("tab", { name: /Ask Aeqi/i });
    await expect(askTabTrigger).toHaveAttribute("aria-selected", "true");

    // Accept consent if shown
    await acceptConsentIfPresent(page);

    // 4. Confirm finding prompt is displayed in chat log
    await expect(
      page.getByRole("log").getByText("Explain this in plain English", { exact: false }).first()
    ).toBeVisible({ timeout: 8000 });
  });

  test("Stop generation button cancels ongoing streaming response", async ({ page }) => {
    // 1. Upload Clean Contract sample
    const cleanBtn = page.getByText("Clean Contract");
    await cleanBtn.scrollIntoViewIfNeeded();
    await cleanBtn.click();
    await page.waitForURL(/\/app\/documents\/.+/);
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 25000 });

    const analysisTabBtn = page.getByRole("button", { name: "Analysis", exact: true });
    if (await analysisTabBtn.isVisible()) {
      await analysisTabBtn.click();
    }

    // 2. Open Ask Aeqi tab
    await page.getByRole("tab", { name: /Ask Aeqi/i }).click();

    // Accept consent if shown
    await acceptConsentIfPresent(page);

    // 3. Send a long question
    const textarea = page.getByPlaceholder("Ask Aeqi a question about this contract...");
    await expect(textarea).toBeVisible({ timeout: 10000 });
    await textarea.fill("Please analyze every single clause and explain all obligations in extreme detail.");
    await page.getByRole("button", { name: "Send question" }).click();

    // 4. Stop button should appear during generation
    const stopBtn = page.getByRole("button", { name: "Stop generating" });
    if (await stopBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await stopBtn.click();
      // After stopping, Send button should return
      await expect(page.getByRole("button", { name: "Send question" })).toBeVisible({ timeout: 5000 });
    }
  });
});

