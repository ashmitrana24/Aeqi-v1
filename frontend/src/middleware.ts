import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

function isValidNextPath(path: string | null | undefined): boolean {
  if (!path || typeof path !== "string") return false;
  const trimmed = path.trim();
  if (!trimmed.startsWith("/") || trimmed.startsWith("//") || trimmed.startsWith("/\\")) {
    return false;
  }
  if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(trimmed)) {
    return false;
  }
  return true;
}

export function middleware(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const sessionCookie = request.cookies.get("cg_session")?.value;

  // Protect /app and subroutes
  if (pathname.startsWith("/app")) {
    if (!sessionCookie) {
      const target = pathname + search;
      const safeNext = isValidNextPath(target) ? target : "/app";
      const loginUrl = new URL("/login", request.url);
      loginUrl.searchParams.set("next", safeNext);
      return NextResponse.redirect(loginUrl);
    }
  }

  // If user is already authenticated and visits /login without explicit switch or next, redirect to /app
  if (pathname === "/login") {
    const rawNext = request.nextUrl.searchParams.get("next");
    if (sessionCookie && !request.nextUrl.searchParams.has("mode")) {
      const destination = isValidNextPath(rawNext) ? rawNext! : "/app";
      return NextResponse.redirect(new URL(destination, request.url));
    }
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/app/:path*", "/login"],
};
