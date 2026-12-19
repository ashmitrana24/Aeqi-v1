import { test } from "@playwright/test";
import path from "path";

const screenshotsDir = path.resolve(__dirname, "../../docs/screenshots");

test.describe("Full-Page Visual Verification & Screenshots", () => {
  test("Capture all screens at 1440px and 390px in light and dark themes", async ({ page }) => {
    // 1. PUBLIC MARKETING LANDING PAGE
    // Desktop Light (1440px)
    await page.setViewportSize({ width: 1440, height: 950 });
    await page.goto("/");
    await page.waitForLoadState("networkidle");
    // Let the navbar logo finish its 2.45s draw-in before capturing.
    await page.locator(".aeqi-logo-animated .aeqi-word").evaluate((el) =>
      Promise.all(el.getAnimations().map((a) => a.finished)),
    );
    await page.screenshot({
      path: path.join(screenshotsDir, "landing-desktop-light.png"),
      fullPage: true,
    });

    // Mobile Light (390px)
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(300);
    await page.screenshot({
      path: path.join(screenshotsDir, "landing-mobile-390-light.png"),
      fullPage: true,
    });

    // 2. AUTHENTICATION SCREENS
    // Login Desktop (1440px)
    await page.setViewportSize({ width: 1440, height: 950 });
    await page.goto("/login");
    await page.waitForLoadState("networkidle");
    await page.screenshot({
      path: path.join(screenshotsDir, "login-desktop.png"),
      fullPage: true,
    });

    // Login Mobile (390px)
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(300);
    await page.screenshot({
      path: path.join(screenshotsDir, "login-mobile-390.png"),
      fullPage: true,
    });

    // 3. WORKBENCH HOME SCREEN
    // Desktop Light (1440px)
    await page.setViewportSize({ width: 1440, height: 950 });
    await page.goto("/app");
    if (page.url().includes("/login")) {
      await page.getByLabel("Email address").fill("test@example.com");
      await page.getByLabel("Password", { exact: true }).fill("ValidPassword123!");
      await page.getByRole("button", { name: "Sign in" }).click();
      await page.waitForURL(/\/app/);
    }
    await page.waitForLoadState("networkidle");
    await page.screenshot({
      path: path.join(screenshotsDir, "home-desktop-light.png"),
      fullPage: true,
    });

    // Desktop Dark (1440px)
    const darkModeToggle = page.getByLabel(/Switch to dark mode/i);
    if (await darkModeToggle.isVisible()) {
      await darkModeToggle.click();
      await page.waitForTimeout(300);
      await page.screenshot({
        path: path.join(screenshotsDir, "home-desktop-dark.png"),
        fullPage: true,
      });
    }

    // Mobile Light (390px)
    await page.setViewportSize({ width: 390, height: 844 });
    const lightModeToggle = page.getByLabel(/Switch to light mode/i);
    if (await lightModeToggle.isVisible()) {
      await lightModeToggle.click();
      await page.waitForTimeout(300);
    }
    await page.screenshot({
      path: path.join(screenshotsDir, "home-mobile-light.png"),
      fullPage: true,
    });

    // 4. REPORT SCREEN
    await page.setViewportSize({ width: 1440, height: 950 });
    await page.goto("/app");
    const sampleBtn = page.getByText("Amount & Date Discrepancy");
    if (await sampleBtn.isVisible()) {
      await sampleBtn.click();
      // Earlier specs may have uploaded this sample already: then the app shows a
      // duplicate notice with a link instead of navigating.
      const existing = page.getByRole("link", { name: "View existing document" });
      await Promise.race([
        page.waitForURL(/\/app\/documents\/.+/),
        existing.waitFor().then(() => existing.click()).catch(() => {}),
      ]);
      await page.waitForURL(/\/app\/documents\/.+/);
      await page.waitForSelector('[data-testid="risk-badge"]', { timeout: 30000 });
      await page.waitForTimeout(1000);

      // Report Desktop
      await page.screenshot({
        path: path.join(screenshotsDir, "report-desktop-light.png"),
        fullPage: true,
      });

      // Report Mobile (390px)
      await page.setViewportSize({ width: 390, height: 844 });
      await page.waitForTimeout(500);
      await page.screenshot({
        path: path.join(screenshotsDir, "report-mobile-light.png"),
        fullPage: true,
      });
    }
  });
});
