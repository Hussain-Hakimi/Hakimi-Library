
import type { NextConfig } from "next";

function getBackendOrigin(): string {
  const configuredOrigin =
    process.env.BACKEND_ORIGIN ||
    (process.env.NODE_ENV === "production" ? "" : "http://localhost:8000");

  if (!configuredOrigin) {
    throw new Error("BACKEND_ORIGIN is required for production builds.");
  }

  let backendUrl: URL;

  try {
    backendUrl = new URL(configuredOrigin);
  } catch {
    throw new Error("BACKEND_ORIGIN must be a valid absolute HTTP(S) origin.");
  }

  if (
    !["http:", "https:"].includes(backendUrl.protocol) ||
    backendUrl.username ||
    backendUrl.password ||
    backendUrl.pathname !== "/" ||
    backendUrl.search ||
    backendUrl.hash
  ) {
    throw new Error(
      "BACKEND_ORIGIN must contain only the backend origin, without a path, query, or credentials.",
    );
  }

  return backendUrl.origin;
}

const nextConfig: NextConfig = {
  poweredByHeader: false,
  output: "standalone",

  // Prevent Next.js from automatically changing trailing slashes.
  // This is important when proxying requests to Django.
  skipTrailingSlashRedirect: true,

  async rewrites() {
    const backendOrigin = getBackendOrigin();

    return [
      {
        // Match requests under /api.
        source: "/api/:path*",

        // Always forward API requests with a trailing slash,
        // as expected by Django's APPEND_SLASH behavior.
        destination: `${backendOrigin}/api/:path*/`,
      },
    ];
  },
};

export default nextConfig;
