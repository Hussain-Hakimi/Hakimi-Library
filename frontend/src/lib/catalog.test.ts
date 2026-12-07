import { afterEach, describe, expect, it, vi } from "vitest";

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllEnvs();
  vi.resetModules();
});

describe("catalog client", () => {
  it("uses the configured backend origin for catalog requests", async () => {
    vi.stubEnv("BACKEND_ORIGIN", "https://api.example.invalid");
    vi.resetModules();
    const { getBooks } = await import("./catalog");
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({ count: 0, results: [] }), { status: 200 }));

    await getBooks();

    expect(fetchMock).toHaveBeenCalledWith("https://api.example.invalid/api/books/", expect.any(Object));
  });
});
