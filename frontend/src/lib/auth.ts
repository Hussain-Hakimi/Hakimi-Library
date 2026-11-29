export type User = { id: number; username: string; email: string; first_name: string; last_name: string; role: string };
const apiBase = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api";

function csrfToken() { return document.cookie.split("; ").find(row => row.startsWith("csrftoken="))?.split("=")[1] ?? ""; }

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (init.method && init.method !== "GET") await fetch(`${apiBase}/csrf/`, { credentials: "include" });
  const response = await fetch(`${apiBase}${path}`, { ...init, credentials: "include", headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken(), ...init.headers } });
  if (!response.ok) { const body = await response.json().catch(() => ({})); throw new Error(body.detail || body.non_field_errors?.[0] || "درخواست انجام نشد. دوباره تلاش کنید."); }
  return response.status === 204 ? undefined as T : response.json() as Promise<T>;
}

export const currentUser = () => api<User>("/auth/profile/");
