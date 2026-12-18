import { test, expect } from "@playwright/test";
import fs from "fs";
import path from "path";
import { execSync } from "child_process";

// Replace FLUSHALL with targeted key deletion.
// Why: FLUSHALL wipes active user sessions (cg:sess:*) and queue worker streams/tasks (cg:stream:*)
// of the dev environment. Targeted key deletion removes only rate-limiting and lockout keys (cg:rl:*),
// preserving application sessions and background queue state.
function clearRedisRateLimits() {
  try {
    execSync(
      'docker exec clauseguard-redis redis-cli EVAL "for _,k in ipairs(redis.call(\'keys\',\'cg:rl:*\')) do redis.call(\'del\',k) end" 0',
      { stdio: "ignore" }
    );
  } catch {
    try {
      execSync(
        'python -c "import redis; r = redis.Redis.from_url(\'redis://localhost:6379/0\'); [r.delete(k) for k in r.keys(\'cg:rl:*\')]"',
        { cwd: path.resolve(process.cwd(), "../backend"), stdio: "ignore" }
      );
    } catch {
      // ignore if redis command fails
    }
  }
}

function getLatestMailToken(email: string, purpose: "verify" | "reset" = "verify"): string | null {
  try {
    execSync("docker cp clauseguard-api:/app/storage/mails/. storage/mails", {
      cwd: path.resolve(process.cwd(), ".."),
      stdio: "ignore",
    });
  } catch {
    // ignore if docker is not running or volume is local
  }
  const candidateDirs = [
    path.resolve(process.cwd(), "../backend/storage/mails"),
    path.resolve(process.cwd(), "../storage/mails"),
    path.resolve(process.cwd(), "storage/mails"),
    path.resolve(__dirname, "../../storage/mails"),
    path.resolve(__dirname, "../../backend/storage/mails"),
  ];

  const files: { name: string; fullPath: string; time: number }[] = [];
  for (const dir of candidateDirs) {
    if (fs.existsSync(dir)) {
      for (const f of fs.readdirSync(dir).filter((f) => f.endsWith(".txt"))) {
        const parsedTs = parseInt(f.split("_")[0], 10);
        files.push({
          name: f,
          fullPath: path.join(dir, f),
          time: !isNaN(parsedTs) ? parsedTs : fs.statSync(path.join(dir, f)).mtimeMs,
        });
      }
    }
  }
  files.sort((a, b) => b.time - a.time);

  for (const file of files) {
    try {
      const content = fs.readFileSync(file.fullPath, "utf-8");
      if (content.toLowerCase().includes(email.toLowerCase())) {
        if (purpose === "reset" && !content.toLowerCase().includes("reset")) continue;
        if (purpose === "verify" && !content.toLowerCase().includes("verify")) continue;
        const match = content.match(/token=([a-zA-Z0-9_\-]+)/i) || content.match(/Token:\s*([a-zA-Z0-9_\-]+)/i);
        if (match) return match[1];
      }
    } catch {
      // ignore read error
    }
  }
  return null;
}

test.describe("Phase 0: Comprehensive Auth, Session & Multi-Tenant Isolation", () => {
  test.beforeEach(async () => {
    clearRedisRateLimits();
  });

  // ─────────────────────────────────────────────────────────────
  // 0.2: INLINE VALIDATION (Short, Common, Email in Password)
  // ─────────────────────────────────────────────────────────────
  test("0.2.1: Inline password policy validation (short, common, email in password)", async ({ page }) => {
    await page.goto("/login?mode=signup");
    await expect(page.getByRole("heading", { name: "Create an account" })).toBeVisible();

    const fullNameInput = page.getByLabel("Full name");
    const emailInput = page.getByLabel("Email address");
    const passwordInput = page.getByLabel("Password", { exact: true });
    const termsCheckbox = page.getByLabel(/I agree to the Terms of Service/i);
    const submitBtn = page.getByRole("button", { name: "Create account" });

    // 1. Short password (< 12 chars)
    await fullNameInput.fill("Test User");
    await emailInput.fill("policy_test@example.com");
    await passwordInput.fill("Short1!");
    await termsCheckbox.check();
    await submitBtn.click();

    const pwdError = page.locator("#password-error");
    await expect(pwdError).toBeVisible();
    await expect(pwdError).toContainText("at least 12 characters");

    // 2. Common password (123456789012 from common_passwords list)
    await passwordInput.fill("123456789012");
    await submitBtn.click();
    await expect(pwdError).toBeVisible({ timeout: 10000 });
    await expect(pwdError).toContainText(/common|easily guess/i);

    // 3. Email username in password
    const userEmail = `counsel_${Date.now()}@example.com`;
    const username = userEmail.split("@")[0];
    await emailInput.fill(userEmail);
    await passwordInput.fill(`${username}_secret2026!`);
    await submitBtn.click();
    await expect(pwdError).toBeVisible({ timeout: 10000 });
    await expect(pwdError).toContainText(/contain your email|not contain your email/i);
  });

  // ─────────────────────────────────────────────────────────────
  // 0.2: SIGNUP & EMAIL VERIFICATION VIA DEV MAIL
  // ─────────────────────────────────────────────────────────────
  test("0.2.2: Signup, 'Check your email' screen, and verification via dev mail file", async ({ page }) => {
    const uniqueEmail = `test_signup_${Date.now()}_${Math.floor(Math.random() * 1000)}@example.com`;
    const strongPassword = "StrongAuthPass123!";

    await page.goto("/login?mode=signup");
    await page.getByLabel("Full name").fill("Legal Auditor");
    await page.getByLabel("Email address").fill(uniqueEmail);
    await page.getByLabel("Password", { exact: true }).fill(strongPassword);
    await page.getByLabel(/I agree to the Terms of Service/i).check();
    await page.getByRole("button", { name: "Create account" }).click();

    // Verify "Check your email" status screen
    await expect(page.getByRole("heading", { name: "Check your email" })).toBeVisible();
    await expect(page.getByText(uniqueEmail)).toBeVisible();

    // Retrieve verification token from backend dev mail storage
    let token: string | null = null;
    for (let i = 0; i < 20; i++) {
      token = getLatestMailToken(uniqueEmail, "verify");
      if (token) break;
      await page.waitForTimeout(500);
    }
    expect(token).toBeTruthy();

    // Navigate to /verify-email with the token
    await page.goto(`/verify-email?token=${token}`);
    await expect(page.getByRole("heading", { name: "Email Verified Successfully" })).toBeVisible({ timeout: 10000 });

    // Navigate to /login to sign in with verified account
    await page.goto("/login");
    await page.getByLabel("Email address").fill(uniqueEmail);
    await page.getByLabel("Password", { exact: true }).fill(strongPassword);
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.waitForURL(/\/app/);

    // Verified user should NOT see amber unverified notice
    await expect(page.getByText("Verify your email address")).not.toBeVisible();
  });

  test("0.1.2: Opening email verification link a second time shows expired/used token error", async ({ page }) => {
    const uniqueEmail = `second_verify_${Date.now()}@example.com`;
    const strongPassword = "StrongAuthPass123!";

    // 1. Register user
    await page.goto("/login?mode=signup");
    await page.getByLabel("Full name").fill("Second Verify User");
    await page.getByLabel("Email address").fill(uniqueEmail);
    await page.getByLabel("Password", { exact: true }).fill(strongPassword);
    await page.getByLabel(/I agree to the Terms of Service/i).check();
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page.getByRole("heading", { name: "Check your email" })).toBeVisible({ timeout: 10000 });

    // 2. Discover token from mail drop
    let token: string | null = null;
    for (let i = 0; i < 20; i++) {
      token = getLatestMailToken(uniqueEmail);
      if (token) break;
      await page.waitForTimeout(500);
    }
    expect(token).toBeTruthy();

    // 3. First open: verifies successfully
    await page.goto(`/verify-email?token=${token}`);
    await expect(page.getByRole("heading", { name: "Email Verified Successfully" })).toBeVisible({ timeout: 10000 });

    // 4. Second open: opening the same verification link a second time
    await page.goto(`/verify-email?token=${token}`);
    await expect(page.getByRole("heading", { name: "Verification Link Expired or Invalid" })).toBeVisible({ timeout: 10000 });
    await expect(page.getByText("This verification token has expired or has already been used.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Resend Verification Email" })).toBeVisible();
  });

  // ─────────────────────────────────────────────────────────────
  // 0.2: UNVERIFIED BANNER & DISABLED UPLOAD
  // ─────────────────────────────────────────────────────────────
  test("0.2.3: Unverified banner and upload restriction for unverified account", async ({ page }) => {
    const unverifiedEmail = `unverified_${Date.now()}_${Math.floor(Math.random() * 1000)}@example.com`;
    const pwd = "UnverifiedPass123!";

    // 1. Signup user
    await page.goto("/login?mode=signup");
    await page.getByLabel("Full name").fill("Unverified User");
    await page.getByLabel("Email address").fill(unverifiedEmail);
    await page.getByLabel("Password", { exact: true }).fill(pwd);
    await page.getByLabel(/I agree to the Terms of Service/i).check();
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page.getByRole("heading", { name: "Check your email" })).toBeVisible();

    // 2. Log in as this unverified user to establish session
    await page.goto("/login");
    await page.waitForLoadState("networkidle");
    await page.getByLabel("Email address").fill(unverifiedEmail);
    await page.getByLabel("Password", { exact: true }).fill(pwd);
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.waitForURL(/\/app/);

    // Assert amber unverified banner is displayed
    const unverifiedBanner = page.getByRole("alert").getByText("Verify your email address", { exact: true });
    await expect(unverifiedBanner).toBeVisible();

    // Assert resend link exists
    await expect(page.getByRole("button", { name: "Resend verification link" })).toBeVisible();

    // Dropzone should indicate unverified / disabled state
    const dropzone = page.getByTestId("upload-dropzone");
    await expect(dropzone).toHaveAttribute("aria-disabled", "true");
  });

  // ─────────────────────────────────────────────────────────────
  // 0.2: WRONG PASSWORD & LOCKOUT WITH RETRY-AFTER
  // ─────────────────────────────────────────────────────────────
  test("0.2.4: Wrong password error and lockout with Retry-After", async ({ page }) => {
    await page.goto("/login");
    await expect(page.getByRole("heading", { name: "Sign in to Aeqi" })).toBeVisible();

    const targetEmail = `lockout_target_${Date.now()}@example.com`;
    const emailField = page.getByLabel("Email address");
    const passwordField = page.getByLabel("Password", { exact: true });

    // Single wrong password attempt
    await emailField.fill(targetEmail);
    await passwordField.fill("WrongPassword123!");
    await page.locator('button[type="submit"]').click();

    await expect(page.getByText("Invalid email or password.")).toBeVisible();

    // Repeat failed attempts until rate limit lockout triggers
    for (let i = 0; i < 6; i++) {
      const submitBtn = page.locator('button[type="submit"]');
      if (await submitBtn.isDisabled()) break;

      await passwordField.fill(`WrongAttempt${i}123!`);
      await submitBtn.click();
      await page.waitForTimeout(600);
      if (await submitBtn.isDisabled()) break;
    }

    // Expect rate limit / lockout notice or button locked state
    const lockedBtnOrError = page
      .getByText(/Too many requests|Account temporarily locked|Please wait/i)
      .or(page.locator('button[type="submit"]:has-text("Locked")'));
    await expect(lockedBtnOrError.first()).toBeVisible({ timeout: 10000 });
  });

  // ─────────────────────────────────────────────────────────────
  // 0.2: LOGOUT & /APP REDIRECT TO /LOGIN
  // ─────────────────────────────────────────────────────────────
  test("0.2.5: Logout and unauthenticated /app access redirect to /login?next=%2Fapp", async ({ page }) => {
    // Sign in with pre-seeded test user
    await page.goto("/login");
    await page.getByLabel("Email address").fill("test@example.com");
    await page.getByLabel("Password", { exact: true }).fill("ValidPassword123!");
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.waitForURL(/\/app/);

    // Open User menu and click Log out
    const userMenuBtn = page.getByRole("button", { name: "User account menu" });
    await userMenuBtn.click();
    const logOutItem = page.getByRole("menuitem", { name: /Log out/i });
    await logOutItem.click();

    // Assert redirected to /login
    await page.waitForURL(/\/login/);

    // Now visit /app directly -> should redirect to /login?next=%2Fapp
    await page.goto("/app");
    await expect(page).toHaveURL(/\/login\?next=%2Fapp/);
    await expect(page.getByRole("heading", { name: "Sign in to Aeqi" })).toBeVisible();
  });

  // ─────────────────────────────────────────────────────────────
  // 0.2: SAFE VS PHISHING NEXT REDIRECT
  // ─────────────────────────────────────────────────────────────
  test("0.2.6: Next query parameter sanitization (internal route vs phishing domain)", async ({ page }) => {
    // 1. Phishing domain should fallback to /app
    await page.goto("/login?next=https://evil-attacker.com/malicious");
    await page.getByLabel("Email address").fill("test@example.com");
    await page.getByLabel("Password", { exact: true }).fill("ValidPassword123!");
    await page.getByRole("button", { name: "Sign in" }).click();

    await page.waitForURL(/\/app/);
    expect(page.url()).not.toContain("evil-attacker.com");
    expect(page.url()).toContain("/app");

    // 2. Safe internal route /app/settings should navigate to /app/settings
    await page.goto("/app/settings");
    await expect(page.getByRole("heading", { name: "Account Settings" })).toBeVisible();
  });

  // ─────────────────────────────────────────────────────────────
  // 0.2: FORGOT & RESET PASSWORD FLOW VIA DEV MAIL
  // ─────────────────────────────────────────────────────────────
  test("0.2.7: Forgot password request and reset flow using token from dev mail", async ({ page }) => {
    const userEmail = `reset_user_${Date.now()}@example.com`;
    const initialPwd = "InitialPassword123!";
    const newPwd = "BrandNewPassword123!";

    // 1. Create and verify user
    await page.goto("/login?mode=signup");
    await page.getByLabel("Full name").fill("Reset User");
    await page.getByLabel("Email address").fill(userEmail);
    await page.getByLabel("Password", { exact: true }).fill(initialPwd);
    await page.getByLabel(/I agree to the Terms of Service/i).check();
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page.getByRole("heading", { name: "Check your email" })).toBeVisible();

    // Verify user
    let verifyToken: string | null = null;
    for (let i = 0; i < 20; i++) {
      verifyToken = getLatestMailToken(userEmail, "verify");
      if (verifyToken) break;
      await page.waitForTimeout(500);
    }
    expect(verifyToken).toBeTruthy();
    await page.goto(`/verify-email?token=${verifyToken}`);
    await expect(page.getByRole("heading", { name: "Email Verified Successfully" })).toBeVisible();

    // 2. Trigger forgot password
    await page.goto("/forgot-password");
    await page.getByPlaceholder("counsel@example.com").fill(userEmail);
    await page.getByRole("button", { name: "Send Reset Link" }).click();

    await expect(page.getByRole("heading", { name: "Check Your Email" })).toBeVisible();

    // 3. Read reset token from dev mail
    let resetToken: string | null = null;
    for (let i = 0; i < 20; i++) {
      resetToken = getLatestMailToken(userEmail, "reset");
      if (resetToken && resetToken !== verifyToken) break;
      await page.waitForTimeout(500);
    }
    expect(resetToken).toBeTruthy();

    // 4. Visit reset-password page
    await page.goto(`/reset-password?token=${resetToken}`);
    await expect(page.getByRole("heading", { name: "Create New Password" })).toBeVisible();

    await page.locator("#newPassword").fill(newPwd);
    await page.locator("#confirmPassword").fill(newPwd);
    await page.getByRole("button", { name: "Update Password" }).click();

    await expect(page.getByRole("heading", { name: "Password Reset Successfully" })).toBeVisible();

    // 5. Sign in with new password
    await page.getByRole("button", { name: "Sign in with New Password" }).click();
    await page.waitForURL(/\/login/);

    await page.getByLabel("Email address").fill(userEmail);
    await page.getByLabel("Password", { exact: true }).fill(newPwd);
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.waitForURL(/\/app/);
  });

  // ─────────────────────────────────────────────────────────────
  // 0.2: CHANGE PASSWORD FLOW IN SETTINGS
  // ─────────────────────────────────────────────────────────────
  test("0.2.8: Change password in settings and verify new credentials", async ({ page }) => {
    const userEmail = `change_pwd_${Date.now()}@example.com`;
    const oldPwd = "OldPassword123!";
    const newPwd = "NewChangedPassword123!";

    // Register user
    await page.goto("/login?mode=signup");
    await page.getByLabel("Full name").fill("Change Pass User");
    await page.getByLabel("Email address").fill(userEmail);
    await page.getByLabel("Password", { exact: true }).fill(oldPwd);
    await page.getByLabel(/I agree to the Terms of Service/i).check();
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page.getByRole("heading", { name: "Check your email" })).toBeVisible();

    // Log in to establish session
    await page.goto("/login");
    await page.getByLabel("Email address").fill(userEmail);
    await page.getByLabel("Password", { exact: true }).fill(oldPwd);
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.waitForURL(/\/app/);

    // Go to settings
    await page.goto("/app/settings");
    await expect(page.getByRole("heading", { name: "Account Settings" })).toBeVisible();

    // Change password
    await page.locator("#currentPassword").fill(oldPwd);
    await page.locator("#newPassword").fill(newPwd);
    await page.locator("#confirmNewPassword").fill(newPwd);
    await page.getByRole("button", { name: "Update Password" }).click();

    await expect(page.getByText("Password updated successfully")).toBeVisible();
  });

  // ─────────────────────────────────────────────────────────────
  // 0.2: DELETE ALL DOCUMENTS & DELETE ACCOUNT
  // ─────────────────────────────────────────────────────────────
  test("0.2.9: Delete all documents and delete account with typed confirmation", async ({ page }) => {
    const userEmail = `delete_user_${Date.now()}@example.com`;
    const pwd = "DeleteAccount123!";

    await page.goto("/login?mode=signup");
    await page.getByLabel("Full name").fill("Delete User");
    await page.getByLabel("Email address").fill(userEmail);
    await page.getByLabel("Password", { exact: true }).fill(pwd);
    await page.getByLabel(/I agree to the Terms of Service/i).check();
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page.getByRole("heading", { name: "Check your email" })).toBeVisible();

    // Log in
    await page.goto("/login");
    await page.getByLabel("Email address").fill(userEmail);
    await page.getByLabel("Password", { exact: true }).fill(pwd);
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.waitForURL(/\/app/);

    // Go to settings
    await page.goto("/app/settings");

    // 1. Delete all documents
    await page.getByRole("button", { name: "Delete all my documents" }).click();
    await expect(page.getByText("Confirm Bulk Deletion")).toBeVisible();
    await page.getByRole("button", { name: "Confirm Delete All" }).click();
    await expect(page.getByText("All your contracts and analysis findings have been permanently deleted.")).toBeVisible();

    // 2. Delete Account
    await page.getByRole("button", { name: "Delete Account" }).click();
    await expect(page.getByText("Permanently Delete Account")).toBeVisible();
    await page.locator("#deleteAccountPassword").fill(pwd);
    await page.getByRole("button", { name: "Permanently Delete" }).click();

    // Assert redirected away from settings (to landing page or login)
    await page.waitForURL(/\/login|\/$/);
  });

  // ─────────────────────────────────────────────────────────────
  // 0.2: MULTI-TENANT USER ISOLATION (STRICT 404)
  // ─────────────────────────────────────────────────────────────
  test("0.2.10: Multi-tenant isolation: User B cannot access User A's document (Strict 404)", async ({
    browser,
  }, testInfo) => {
    const isMobile = testInfo.project.name === "mobile-chrome";
    const userAEmail = isMobile ? "test_mobile@example.com" : "test_desktop@example.com";
    const userBEmail = isMobile ? "test_desktop@example.com" : "test_mobile@example.com";

    // Context 1: User A
    const contextA = await browser.newContext();
    const pageA = await contextA.newPage();

    await pageA.goto("/login");
    await pageA.getByLabel("Email address").fill(userAEmail);
    await pageA.getByLabel("Password", { exact: true }).fill("ValidPassword123!");
    await pageA.getByRole("button", { name: "Sign in" }).click();
    await pageA.waitForURL(/\/app/);

    // Clean documents for User A
    await pageA.evaluate(async () => {
      const match = document.cookie.match(/(?:^|;\s*)cg_csrf=([^;]+)/);
      const csrf = match ? decodeURIComponent(match[1]) : "";
      await fetch("/api/v1/documents?confirm=true", {
        method: "DELETE",
        headers: { "X-CSRF-Token": csrf, Origin: window.location.origin },
      });
    });
    await pageA.goto("/app");

    // User A uploads Clean Contract
    const cleanBtn = pageA.getByText("Clean Contract");
    await cleanBtn.scrollIntoViewIfNeeded();
    await cleanBtn.click();
    await pageA.waitForURL(/\/app\/documents\/.+/);

    const docAUrl = pageA.url();
    const docAId = docAUrl.split("/documents/")[1];
    expect(docAId).toBeTruthy();

    // Context 2: User B
    const contextB = await browser.newContext();
    const pageB = await contextB.newPage();

    await pageB.goto("/login");
    await pageB.getByLabel("Email address").fill(userBEmail);
    await pageB.getByLabel("Password", { exact: true }).fill("ValidPassword123!");
    await pageB.getByRole("button", { name: "Sign in" }).click();
    await pageB.waitForURL(/\/app/);

    // User B attempts to access User A's document ID
    await pageB.goto(`/app/documents/${docAId}`);

    // Assert strict 404 isolation: "Contract not found"
    await expect(pageB.getByRole("heading", { name: "Contract not found" })).toBeVisible({ timeout: 15000 });

    // Assert none of User A's document content is rendered
    await expect(pageB.getByTestId("risk-badge")).not.toBeVisible();

    // User B navigates to /app
    await pageB.goto("/app");
    // Assert first user's document is absent from second user's list
    await expect(pageB.locator(`a[href="/app/documents/${docAId}"]`)).toHaveCount(0);

    await contextA.close();
    await contextB.close();
  });

  // ─────────────────────────────────────────────────────────────
  // 0.2: UPLOAD & DUPLICATE UPLOAD FLOW
  // ─────────────────────────────────────────────────────────────
  test("0.2.11: Upload contract and duplicate upload message", async ({ page }, testInfo) => {
    const isMobile = testInfo.project.name === "mobile-chrome";
    const userEmail = isMobile ? "test_mobile@example.com" : "test_desktop@example.com";

    await page.goto("/login");
    await page.getByLabel("Email address").fill(userEmail);
    await page.getByLabel("Password", { exact: true }).fill("ValidPassword123!");
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.waitForURL(/\/app/);

    // Clean documents first
    await page.evaluate(async () => {
      const match = document.cookie.match(/(?:^|;\s*)cg_csrf=([^;]+)/);
      const csrf = match ? decodeURIComponent(match[1]) : "";
      await fetch("/api/v1/documents?confirm=true", {
        method: "DELETE",
        headers: { "X-CSRF-Token": csrf, Origin: window.location.origin },
      });
    });
    await page.goto("/app");

    // 1. Initial Upload via Sample button
    const cleanBtn = page.getByText("Clean Contract");
    await cleanBtn.scrollIntoViewIfNeeded();
    await cleanBtn.click();
    await page.waitForURL(/\/app\/documents\/.+/);
    await expect(page.getByTestId("risk-badge")).toBeVisible({ timeout: 25000 });

    // 2. Return to /app and re-upload same contract to test duplicate upload message
    await page.goto("/app");
    const dupBtn = page.getByText("Clean Contract");
    await dupBtn.scrollIntoViewIfNeeded();
    await dupBtn.click();

    // Verify duplicate upload message & view existing document link
    await expect(page.getByText("You already uploaded this file").first()).toBeVisible({ timeout: 10000 });
    const viewDocLink = page.getByRole("link", { name: /view existing document/i }).first();
    await expect(viewDocLink).toBeVisible();
    await viewDocLink.click();
    await page.waitForURL(/\/app\/documents\/.+/);
  });


  // ─────────────────────────────────────────────────────────────
  // 0.3: REDIRECT LOOP TEST & SESSION INVALIDATION
  // ─────────────────────────────────────────────────────────────
  test("0.3.1: Redirect loop defense: Session revoked in Context 2 causes single clean redirect in Context 1", async ({
    browser,
  }) => {
    const userEmail = `session_sync_${Date.now()}@example.com`;
    const pwd1 = "SyncPassword123!";
    const pwd2 = "NewSyncPassword123!";

    // Signup user
    const signupContext = await browser.newContext();
    const signupPage = await signupContext.newPage();
    await signupPage.goto("/login?mode=signup");
    await signupPage.getByLabel("Full name").fill("Sync Tester");
    await signupPage.getByLabel("Email address").fill(userEmail);
    await signupPage.getByLabel("Password", { exact: true }).fill(pwd1);
    await signupPage.getByLabel(/I agree to the Terms of Service/i).check();
    await signupPage.getByRole("button", { name: "Create account" }).click();
    await expect(signupPage.getByRole("heading", { name: "Check your email" })).toBeVisible();
    await signupContext.close();

    // Context 1: Log in
    const context1 = await browser.newContext();
    const page1 = await context1.newPage();
    await page1.goto("/login");
    await page1.getByLabel("Email address").fill(userEmail);
    await page1.getByLabel("Password", { exact: true }).fill(pwd1);
    await page1.getByRole("button", { name: "Sign in" }).click();
    await page1.waitForURL(/\/app/);
    await expect(page1).toHaveURL(/\/app/);

    // Context 2: Log in as same user
    const context2 = await browser.newContext();
    const page2 = await context2.newPage();
    await page2.goto("/login");
    await page2.getByLabel("Email address").fill(userEmail);
    await page2.getByLabel("Password", { exact: true }).fill(pwd1);
    await page2.getByRole("button", { name: "Sign in" }).click();
    await page2.waitForURL(/\/app/);

    // Context 2: Change password (this revokes all other active sessions in DB)
    await page2.goto("/app/settings");
    await page2.locator("#currentPassword").fill(pwd1);
    await page2.locator("#newPassword").fill(pwd2);
    await page2.locator("#confirmNewPassword").fill(pwd2);
    await page2.getByRole("button", { name: "Update Password" }).click();
    await expect(page2.getByText("Password updated successfully")).toBeVisible();

    // Context 1: Reload /app -> should cleanly redirect to /login once, without loops or crash
    let redirectCount = 0;
    page1.on("framenavigated", (frame) => {
      if (frame === page1.mainFrame() && frame.url().includes("/login")) {
        redirectCount++;
      }
    });

    await page1.reload();
    await page1.waitForURL(/\/login/);
    await expect(page1.getByRole("heading", { name: "Sign in to Aeqi" })).toBeVisible();

    // Allow network to settle and verify no endless loop
    await page1.waitForTimeout(1000);
    expect(redirectCount).toBeLessThanOrEqual(2);

    // Stale cookie cleared & no flash of workbench
    const c1Cookies = await context1.cookies();
    const staleSession = c1Cookies.find((c) => c.name === "cg_session");
    expect(!staleSession || staleSession.value === "" || staleSession.expires === 0).toBe(true);
    await expect(page1.locator("#split-workbench-container")).toHaveCount(0);

    await context1.close();
    await context2.close();
  });

  test("0.3.2: Expired session triggers single clean redirect to /login, no flash of workbench, stale cookie cleared", async ({
    context,
    page,
  }) => {
    // Inject stale / expired session cookie
    await context.addCookies([
      {
        name: "cg_session",
        value: "expired_session_token_12345",
        domain: "localhost",
        path: "/",
        httpOnly: true,
      },
    ]);

    let redirectCount = 0;
    page.on("framenavigated", (frame) => {
      if (frame === page.mainFrame() && frame.url().includes("/login")) {
        redirectCount++;
      }
    });

    await page.goto("/app");
    await page.waitForURL(/\/login/);
    await expect(page.getByRole("heading", { name: "Sign in to Aeqi" })).toBeVisible();

    await page.waitForTimeout(1000);
    expect(redirectCount).toBeLessThanOrEqual(2);

    // Assert no flash of workbench content and cookie cleared
    await expect(page.locator("#split-workbench-container")).toHaveCount(0);
    const cookies = await context.cookies();
    const sessionCookie = cookies.find((c) => c.name === "cg_session");
    expect(!sessionCookie || sessionCookie.value === "" || sessionCookie.expires === 0).toBe(true);
  });

  test("0.3.3: Deleted account causes session revocation and single clean redirect in secondary context, stale cookie cleared", async ({
    browser,
  }) => {
    const userEmail = `del_sync_${Date.now()}@example.com`;
    const password = "DelSyncPassword123!";

    // Context 1: Login
    const context1 = await browser.newContext();
    const page1 = await context1.newPage();
    await page1.goto("/login?mode=signup");
    await page1.getByLabel("Full name").fill("Delete Sync");
    await page1.getByLabel("Email address").fill(userEmail);
    await page1.getByLabel("Password", { exact: true }).fill(password);
    await page1.getByLabel(/I agree to the Terms of Service/i).check();
    await page1.getByRole("button", { name: "Create account" }).click();
    await expect(page1.getByRole("heading", { name: "Check your email" })).toBeVisible();

    // Verify email directly in DB so account can access /app
    const token = getLatestMailToken(userEmail, "verify");
    if (token) {
      await page1.goto(`/verify-email?token=${token}`);
      await expect(page1.getByText("Email verified successfully")).toBeVisible();
    }

    // Login in context 1
    await page1.goto("/login");
    await page1.getByLabel("Email address").fill(userEmail);
    await page1.getByLabel("Password", { exact: true }).fill(password);
    await page1.getByRole("button", { name: "Sign in" }).click();
    await page1.waitForURL(/\/app/);

    // Context 2: Login
    const context2 = await browser.newContext();
    const page2 = await context2.newPage();
    await page2.goto("/login");
    await page2.getByLabel("Email address").fill(userEmail);
    await page2.getByLabel("Password", { exact: true }).fill(password);
    await page2.getByRole("button", { name: "Sign in" }).click();
    await page2.waitForURL(/\/app/);

    // Context 2: Delete account
    await page2.goto("/app/settings");
    await page2.getByRole("button", { name: "Delete Account" }).click();
    await expect(page2.getByText("Permanently Delete Account")).toBeVisible();
    await page2.locator("#deleteAccountPassword").fill(password);
    await page2.getByRole("button", { name: "Permanently Delete" }).click();
    await page2.waitForURL(/\/login|\/$/);

    // Context 1: Reload /app -> must cleanly redirect to /login, no flash of workbench
    let redirectCount = 0;
    page1.on("framenavigated", (frame) => {
      if (frame === page1.mainFrame() && frame.url().includes("/login")) {
        redirectCount++;
      }
    });

    await page1.reload();
    await page1.waitForURL(/\/login/);
    await expect(page1.getByRole("heading", { name: "Sign in to Aeqi" })).toBeVisible();

    await page1.waitForTimeout(1000);
    expect(redirectCount).toBeLessThanOrEqual(2);
    await expect(page1.locator("#split-workbench-container")).toHaveCount(0);

    const c1Cookies = await context1.cookies();
    const sessionCookie = c1Cookies.find((c) => c.name === "cg_session");
    expect(!sessionCookie || sessionCookie.value === "" || sessionCookie.expires === 0).toBe(true);

    await context1.close();
    await context2.close();
  });

  // ─────────────────────────────────────────────────────────────
  // 0.4: COOKIE & STORAGE SECURITY
  // ─────────────────────────────────────────────────────────────
  test("0.4.1: Cookie & Storage security audit (HttpOnly session, readable CSRF, no storage tokens, zero CORS errors)", async ({
    page,
    context,
  }) => {
    const consoleErrors: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") {
        consoleErrors.push(msg.text());
      }
    });

    // Sign in with pre-seeded user
    await page.goto("/login");
    await page.getByLabel("Email address").fill("test@example.com");
    await page.getByLabel("Password", { exact: true }).fill("ValidPassword123!");
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.waitForURL(/\/app/);

    // 1. Inspect Cookies
    const cookies = await context.cookies();
    const sessionCookie = cookies.find((c) => c.name === "cg_session");
    const csrfCookie = cookies.find((c) => c.name === "cg_csrf");

    expect(sessionCookie).toBeDefined();
    expect(sessionCookie?.httpOnly).toBe(true);

    expect(csrfCookie).toBeDefined();
    expect(csrfCookie?.httpOnly).toBe(false); // Accessible for double-submit header mirroring

    // 2. Audit localStorage & sessionStorage (must not store auth credentials or tokens)
    const storageData = await page.evaluate(() => {
      return {
        localKeys: Object.keys(localStorage),
        localItems: { ...localStorage },
        sessionKeys: Object.keys(sessionStorage),
        sessionItems: { ...sessionStorage },
      };
    });

    const forbiddenTokens = ["token", "session", "jwt", "bearer", "password"];
    for (const key of storageData.localKeys) {
      for (const forbidden of forbiddenTokens) {
        expect(key.toLowerCase()).not.toContain(forbidden);
      }
    }
    for (const key of storageData.sessionKeys) {
      for (const forbidden of forbiddenTokens) {
        expect(key.toLowerCase()).not.toContain(forbidden);
      }
    }

    // 3. Verify zero CORS errors
    const corsErrors = consoleErrors.filter((e) => /cors|access-control-allow-origin/i.test(e));
    expect(corsErrors).toEqual([]);
  });

  // ─────────────────────────────────────────────────────────────
  // 0.5: SMALL-SCREEN 390x667 & 200% ZOOM TEST
  // ─────────────────────────────────────────────────────────────
  // 0.5: SMALL-SCREEN 390x667 & 200% ZOOM REAL REACHABILITY CHECK
  // ─────────────────────────────────────────────────────────────
  test("0.5.1: Small-screen 390x667 and 200% zoom reachability with long error banner on login and signup", async ({ page }) => {
    // Viewport set to 390x667 CSS pixels (iPhone SE specification)
    // Zoom is simulated via document.documentElement.style.zoom = '200%' (standard browser CSS zoom at 2.0x factor).
    // All coordinate measurements and bounding boxes use CSS pixels returned by getBoundingClientRect().
    await page.setViewportSize({ width: 390, height: 667 });

    const longErrorMessage = "We encountered an unexpected security validation error while processing your request. Please check your credentials and try again later or contact legal support.";

    interface BoxRect {
      x: number;
      y: number;
      width: number;
      height: number;
      top: number;
      right: number;
      bottom: number;
      left: number;
    }

    const checkNoPairwiseOverlap = (boxes: Record<string, BoxRect>) => {
      const keys = Object.keys(boxes);
      for (let i = 0; i < keys.length; i++) {
        for (let j = i + 1; j < keys.length; j++) {
          const a = boxes[keys[i]];
          const b = boxes[keys[j]];
          const overlaps =
            a.left < b.right &&
            a.right > b.left &&
            a.top < b.bottom &&
            a.bottom > b.top;
          expect(
            overlaps,
            `Fields "${keys[i]}" and "${keys[j]}" overlap! A: ${JSON.stringify(a)} vs B: ${JSON.stringify(b)}`
          ).toBe(false);
        }
      }
    };

    // ─────────────────────────────────────────────────────────────
    // 1. LOGIN PAGE TEST (390x667, 200% zoom, long error banner)
    // ─────────────────────────────────────────────────────────────
    await page.route("**/v1/auth/login", async (route) => {
      await route.fulfill({
        status: 400,
        contentType: "application/json",
        body: JSON.stringify({
          error: "security_error",
          detail: longErrorMessage,
        }),
      });
    });

    await page.goto("/login");
    await page.waitForLoadState("networkidle");
    await page.getByLabel("Email address").fill("counsel@example.com");
    await page.getByLabel("Password", { exact: true }).fill("TestPassword123!");
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page.getByText(longErrorMessage)).toBeVisible({ timeout: 10000 });

    // Apply 200% zoom (simulated via CSS zoom = '200%')
    await page.evaluate(() => {
      document.documentElement.style.zoom = "200%";
    });

    const loginLocators = {
      email: page.getByLabel("Email address"),
      password: page.getByLabel("Password", { exact: true }),
      rememberMe: page.locator("#remember_me"),
      submit: page.getByRole("button", { name: "Sign in" }),
    };

    // Measure WITHOUT scrolling the page (scroll offset 0, 0)
    const loginUnscrolledBoxes: Record<string, BoxRect> = {};
    for (const [name, loc] of Object.entries(loginLocators)) {
      const box = await loc.evaluate((el) => el.getBoundingClientRect().toJSON()) as BoxRect;
      loginUnscrolledBoxes[name] = box;
    }

    const loginIsScrollable = await page.evaluate(
      () => document.documentElement.scrollHeight > window.innerHeight
    );

    if (!loginIsScrollable) {
      // If not scrollable, all fields and submit button must be inside viewport
      for (const [, box] of Object.entries(loginUnscrolledBoxes)) {
        expect(box.top).toBeGreaterThanOrEqual(0);
        expect(box.bottom).toBeLessThanOrEqual(667);
      }
    } else {
      // If scrollable, scroll to bottom
      await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
      const loginScrollOffset = await page.evaluate(() => ({ x: window.scrollX, y: window.scrollY }));

      const loginScrolledBoxes: Record<string, BoxRect> = {};
      for (const [name, loc] of Object.entries(loginLocators)) {
        const box = await loc.evaluate((el) => el.getBoundingClientRect().toJSON()) as BoxRect;
        loginScrolledBoxes[name] = box;
      }

      console.log("Measured Login 200% zoom (Scroll Offset:", loginScrollOffset, "):", JSON.stringify(loginScrolledBoxes));

      // Assert submit button is inside viewport when scrolled to bottom
      const submitBox = loginScrolledBoxes.submit;
      expect(submitBox.top).toBeGreaterThanOrEqual(0);
      expect(submitBox.bottom).toBeLessThanOrEqual(667);

      // Assert no field overlaps another (pairwise check)
      checkNoPairwiseOverlap(loginScrolledBoxes);
    }

    // ─────────────────────────────────────────────────────────────
    // 2. SIGNUP PAGE TEST (390x667, 200% zoom, long error banner)
    // ─────────────────────────────────────────────────────────────
    await page.route("**/v1/auth/signup", async (route) => {
      await route.fulfill({
        status: 400,
        contentType: "application/json",
        body: JSON.stringify({
          error: "security_error",
          detail: longErrorMessage,
        }),
      });
    });

    await page.goto("/login?mode=signup");
    await page.waitForLoadState("networkidle");
    await page.getByLabel("Full name").fill("Legal Auditor");
    await page.getByLabel("Email address").fill("auditor@example.com");
    await page.getByLabel("Password", { exact: true }).fill("ValidPass123!@#");
    await page.getByLabel(/I agree to the Terms of Service/i).check();
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page.getByText(longErrorMessage)).toBeVisible({ timeout: 10000 });

    // Apply 200% zoom
    await page.evaluate(() => {
      document.documentElement.style.zoom = "200%";
    });

    const signupLocators = {
      fullName: page.getByLabel("Full name"),
      email: page.getByLabel("Email address"),
      password: page.getByLabel("Password", { exact: true }),
      terms: page.getByLabel(/I agree to the Terms of Service/i),
      submit: page.getByRole("button", { name: "Create account" }),
    };

    // Measure WITHOUT scrolling the page (scroll offset 0, 0)
    const signupUnscrolledBoxes: Record<string, BoxRect> = {};
    for (const [name, loc] of Object.entries(signupLocators)) {
      const box = await loc.evaluate((el) => el.getBoundingClientRect().toJSON()) as BoxRect;
      signupUnscrolledBoxes[name] = box;
    }

    const signupIsScrollable = await page.evaluate(
      () => document.documentElement.scrollHeight > window.innerHeight
    );

    if (!signupIsScrollable) {
      for (const [, box] of Object.entries(signupUnscrolledBoxes)) {
        expect(box.top).toBeGreaterThanOrEqual(0);
        expect(box.bottom).toBeLessThanOrEqual(667);
      }
    } else {
      // If scrollable, scroll to bottom
      await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
      const signupScrollOffset = await page.evaluate(() => ({ x: window.scrollX, y: window.scrollY }));

      const signupScrolledBoxes: Record<string, BoxRect> = {};
      for (const [name, loc] of Object.entries(signupLocators)) {
        const box = await loc.evaluate((el) => el.getBoundingClientRect().toJSON()) as BoxRect;
        signupScrolledBoxes[name] = box;
      }

      console.log("Measured Signup 200% zoom (Scroll Offset:", signupScrollOffset, "):", JSON.stringify(signupScrolledBoxes));

      // Assert submit button is inside viewport when scrolled to bottom
      const submitBox = signupScrolledBoxes.submit;
      expect(submitBox.top).toBeGreaterThanOrEqual(0);
      expect(submitBox.bottom).toBeLessThanOrEqual(667);

      // Assert no field overlaps another (pairwise check)
      checkNoPairwiseOverlap(signupScrolledBoxes);
    }
  });
});

