import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatBytes(bytes: number, decimals = 1): string {
  if (bytes === 0) return "0 B";
  const k = 1024;
  const dm = decimals < 0 ? 0 : decimals;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(dm))} ${sizes[i]}`;
}

export function formatDate(dateString: string): string {
  try {
    const d = new Date(dateString);
    if (isNaN(d.getTime())) return dateString;
    return new Intl.DateTimeFormat("en-US", {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(d);
  } catch {
    return dateString;
  }
}

/**
 * Validates that a redirect path is safely same-origin and cannot trigger an open redirect.
 */
export function isValidNextPath(path: string | null | undefined): boolean {
  if (!path || typeof path !== "string") return false;
  const trimmed = path.trim();
  // Must start with a single slash, not double slash or backslash
  if (!trimmed.startsWith("/") || trimmed.startsWith("//") || trimmed.startsWith("/\\")) {
    return false;
  }
  // Must not contain protocol schemes like javascript: or http: before the path
  if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(trimmed)) {
    return false;
  }
  try {
    const parsed = new URL(trimmed, "http://localhost");
    return parsed.origin === "http://localhost" && parsed.pathname.startsWith("/");
  } catch {
    return false;
  }
}

/**
 * Returns a sanitized redirect path, falling back to /app if invalid.
 */
export function sanitizeNextPath(path: string | null | undefined, fallback: string = "/app"): string {
  if (isValidNextPath(path)) {
    return path!.trim();
  }
  return fallback;
}

/**
 * Translates backend password policy reason codes to human-readable hints
 * without revealing proprietary blacklist details.
 */
export function getPasswordReasonMessage(reason: string | undefined): string | null {
  if (!reason) return null;
  switch (reason) {
    case "too_short":
      return "Password must be at least 12 characters.";
    case "too_long":
      return "Password must be 128 characters or fewer.";
    case "too_common":
      return "This password is too common or easily guessed. Choose a more unique phrase.";
    case "contains_email_or_name":
      return "Password must not contain your email address or name.";
    default:
      return "Password does not meet security requirements.";
  }
}

export const formatPasswordReason = getPasswordReasonMessage;
