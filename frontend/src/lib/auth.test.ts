import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, api } from "./auth";

afterEach(() => {
  vi.restoreAllMocks();
});

describe("same-origin API client", () => {
  it("gets the CSRF token from JSON and sends it with unsafe requests", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ csrfToken: "masked-csrf-token" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ id: 7, username: "reader" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      );

    const result = await api<{ id: number; username: string }>("/auth/login/", {
      method: "POST",
      body: JSON.stringify({ username: "reader", password: "password" }),
    });

    expect(result).toEqual({ id: 7, username: "reader" });
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/csrf/",
      expect.objectContaining({
        method: "GET",
        credentials: "same-origin",
        cache: "no-store",
      }),
    );

    const [requestUrl, requestOptions] = fetchMock.mock.calls[1];
    expect(requestUrl).toBe("/api/auth/login/");
    expect(requestOptions?.credentials).toBe("same-origin");
    expect(requestOptions?.method).toBe("POST");
    expect(new Headers(requestOptions?.headers).get("X-CSRFToken")).toBe(
      "masked-csrf-token",
    );
    expect(new Headers(requestOptions?.headers).get("Content-Type")).toBe(
      "application/json",
    );
  });

  it("does not fetch a CSRF token for safe GET requests", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ id: 7 }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    await api("/auth/profile/");

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/auth/profile/",
      expect.objectContaining({ credentials: "same-origin", method: "GET" }),
    );
  });

  it("does not send the mutation when CSRF token retrieval fails", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response("unavailable", { status: 503 }),
    );

    await expect(
      api("/auth/logout/", { method: "POST" }),
    ).rejects.toThrow("دریافت مجوز امنیتی درخواست ناموفق بود");

    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("returns undefined for successful 204 responses", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ csrfToken: "token" }), { status: 200 }),
      )
      .mockResolvedValueOnce(new Response(null, { status: 204 }));

    await expect(api("/auth/logout/", { method: "POST" })).resolves.toBeUndefined();
  });

  it("preserves the HTTP status on API errors", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "Authentication required." }), {
        status: 403,
        headers: { "Content-Type": "application/json" },
      }),
    );

    await expect(api("/library/favorites/")).rejects.toMatchObject({
      name: "ApiError",
      status: 403,
      message: "Authentication required.",
    } satisfies Partial<ApiError>);
  });
});
