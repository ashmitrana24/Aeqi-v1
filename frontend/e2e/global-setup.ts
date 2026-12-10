import { execSync } from "child_process";
import path from "path";
import { assertE2EMailBackendSafe, E2E_REAL_EMAIL_ERROR } from "./mail-guard";

async function globalSetup() {
  const apiURL = process.env.INTERNAL_API_URL || "http://localhost:8000";

  // 1. Fail fast with a clear message if the API is not reachable or real email is active
  try {
    await assertE2EMailBackendSafe(apiURL);
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : String(err);
    if (message.includes(E2E_REAL_EMAIL_ERROR)) {
      throw err;
    }
    throw new Error(
      `\n================================================================================\n` +
      `[Playwright globalSetup] FATAL: Backend API is not reachable at ${apiURL}\n` +
      `Underlying error: ${message}\n` +
      `Please ensure backend services (API, Postgres, Redis) are running before executing E2E tests.\n` +
      `================================================================================\n`
    );
  }

  // 2. Idempotently create every account the specs use with known passwords using
  // application's Argon2id password-hashing path and reset rate limits/lockouts
  const backendScript = path.resolve(__dirname, "../../backend/scripts/setup_e2e_users.py");
  const backendDir = path.resolve(__dirname, "../../backend");
  try {
    execSync(`python "${backendScript}"`, { cwd: backendDir, stdio: "inherit" });
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : String(err);
    throw new Error(`[Playwright globalSetup] Failed to execute setup_e2e_users.py: ${message}`);
  }
}

export default globalSetup;

