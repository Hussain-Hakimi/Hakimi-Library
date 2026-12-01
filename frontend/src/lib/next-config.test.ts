import { afterEach, describe, expect, it, vi } from "vitest";
import nextConfig from "../../next.config";

afterEach(() => {
  vi.unstubAllEnvs();
});

describe("Next.js API proxy configuration", () => {
  it("rewrites the same-origin API path to the configured backend origin", async () => {
    vi.stubEnv("BACKEND_ORIGIN", "https://hakimi-api.azurewebsites.net");

    const rewrites = await nextConfig.rewrites?.();

    expect(rewrites).toEqual([
      {
        source: "/api/:path*",
        destination: "https://hakimi-api.azurewebsites.net/api/:path*",
      },
    ]);
  });

  it("rejects backend values that contain a path", async () => {
    vi.stubEnv("BACKEND_ORIGIN", "https://hakimi-api.azurewebsites.net/api");

    await expect(nextConfig.rewrites?.()).rejects.toThrow(
      "BACKEND_ORIGIN must contain only the backend origin",
    );
  });
});
