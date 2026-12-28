import type { NextConfig } from "next";
import { isAppOpen } from "./src/lib/app-open";

// A Vercel build with no API address can only be the public website, so close the app there
// unless someone chose otherwise. See docs/DEPLOY.md.
if (process.env.VERCEL && !process.env.INTERNAL_API_URL) {
  process.env.NEXT_PUBLIC_APP_OPEN ??= "false";
}

/**
 * Content-Security-Policy for the web app. Everything is served from our own
 * origin (fonts are self-hosted, the PDF worker is in /public, the API is
 * proxied under /api). The one exception is images.unsplash.com for the
 * landing page's customer-story photos (CustomerStoriesSection.tsx).
 * 'unsafe-inline' scripts are needed by Next.js hydration without nonces;
 * 'unsafe-eval' only in development for React Refresh.
 */
function contentSecurityPolicy(): string {
  const dev = process.env.NODE_ENV !== "production";
  return [
    "default-src 'self'",
    `script-src 'self' 'unsafe-inline'${dev ? " 'unsafe-eval'" : ""}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob: https://images.unsplash.com",
    "font-src 'self' data:",
    "connect-src 'self'",
    "worker-src 'self' blob:",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");
}

const nextConfig: NextConfig = {
  env: { NEXT_PUBLIC_APP_OPEN: process.env.NEXT_PUBLIC_APP_OPEN ?? "true" },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "Content-Security-Policy", value: contentSecurityPolicy() },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(), payment=()" },
        ],
      },
    ];
  },
  async redirects() {
    return [
      {
        source: "/documents/:id",
        destination: "/app/documents/:id",
        permanent: true,
      },
      // The page was online for a few hours on 2026-12-28.
      { source: "/source", destination: "/about", permanent: false },
      {
        source: "/signup",
        destination: "/login?mode=signup",
        permanent: false,
      },
    ];
  },
  async rewrites() {
    if (!isAppOpen()) return [];
    const backendUrl =
      process.env.INTERNAL_API_URL ||
      process.env.NEXT_PUBLIC_API_URL ||
      "http://localhost:8000";
    return [
      {
        source: "/api/:path*",
        destination: `${backendUrl}/:path*`,
      },
    ];
  },
};

export default nextConfig;
