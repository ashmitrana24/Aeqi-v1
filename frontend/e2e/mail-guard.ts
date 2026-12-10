export const E2E_REAL_EMAIL_ERROR =
  "End-to-end tests must run with the e2e override. Real email is on.";

export async function assertE2EMailBackendSafe(
  apiURL: string,
  fetchFn: typeof fetch = fetch,
): Promise<void> {
  const res = await fetchFn(`${apiURL}/healthz`);
  if (!res.ok) {
    throw new Error(`HTTP status ${res.status} from ${apiURL}/healthz`);
  }
  const data = (await res.json()) as { mail_backend?: unknown };
  if (typeof data.mail_backend === "string" && data.mail_backend.toLowerCase() === "smtp") {
    throw new Error(E2E_REAL_EMAIL_ERROR);
  }
}
