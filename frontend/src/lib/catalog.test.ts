import { describe, expect, it, vi } from "vitest";
import { getBooks } from "./catalog";

describe("catalog client", () => {
  it("keeps an empty query valid for catalog requests", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({ count: 0, results: [] }), { status: 200 }));
    await getBooks();
    expect(fetchMock).toHaveBeenCalledWith("http://localhost:8000/api/books/", expect.any(Object));
    fetchMock.mockRestore();
  });
});
