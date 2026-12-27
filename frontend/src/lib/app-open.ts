/**
 * Whether the signed-in app is available. Set NEXT_PUBLIC_APP_OPEN=false at build time to
 * publish only the public website, with no API behind it. Any other value means open.
 */
export function isAppOpen(): boolean {
  return process.env.NEXT_PUBLIC_APP_OPEN !== "false";
}
