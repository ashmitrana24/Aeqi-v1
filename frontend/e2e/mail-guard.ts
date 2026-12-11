export const E2E_REAL_EMAIL_ERROR =
  "End-to-end tests must run with the e2e override. Real email is on.";

const DEFAULT_TIMEOUT_MS = 5000;
const DEFAULT_RETRY_DELAY_MS = 500;
const MAX_ATTEMPTS = 2;

export interface MailGuardOptions {
  timeoutMs?: number;
  retryDelayMs?: number;
}

class DefinitiveUnsafeBackendError extends Error {}

async function checkMailBackendOnce(
  apiURL: string,
  fetchFn: typeof fetch,
  timeoutMs: number,
): Promise<void> {
  const controller = new AbortController();
  let timer: ReturnType<typeof setTimeout> | undefined;

  const timeoutPromise = new Promise<never>((_, reject) => {
    timer = setTimeout(() => {
      controller.abort();
      reject(new Error("Request timed out"));
    }, timeoutMs);
  });

  try {
    const data = await Promise.race([
      (async () => {
        const res = await fetchFn(`${apiURL}/healthz`, { signal: controller.signal });
        if (!res.ok) {
          throw new Error(`Non-2xx status: ${res.status}`);
        }
        return (await res.json()) as unknown;
      })(),
      timeoutPromise,
    ]);

    const mailBackend =
      typeof data === "object" && data !== null && !Array.isArray(data)
        ? (data as { mail_backend?: unknown }).mail_backend
        : undefined;

    if (mailBackend !== "console") {
      throw new DefinitiveUnsafeBackendError(E2E_REAL_EMAIL_ERROR);
    }
  } finally {
    if (timer !== undefined) {
      clearTimeout(timer);
    }
  }
}

export async function assertE2EMailBackendSafe(
  apiURL: string,
  fetchFn: typeof fetch = fetch,
  options: MailGuardOptions = {},
): Promise<void> {
  const timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS;
  const retryDelayMs = options.retryDelayMs ?? DEFAULT_RETRY_DELAY_MS;

  for (let attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
    try {
      await checkMailBackendOnce(apiURL, fetchFn, timeoutMs);
      return;
    } catch (err: unknown) {
      if (err instanceof DefinitiveUnsafeBackendError) {
        throw new Error(E2E_REAL_EMAIL_ERROR);
      }
      if (attempt < MAX_ATTEMPTS) {
        if (retryDelayMs > 0) {
          await new Promise((resolve) => setTimeout(resolve, retryDelayMs));
        }
        continue;
      }
      throw new Error(E2E_REAL_EMAIL_ERROR);
    }
  }
}
