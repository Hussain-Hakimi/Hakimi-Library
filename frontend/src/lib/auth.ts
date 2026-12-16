export type User = {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  role: string;
  can_publish_articles?: boolean;
  google_linked: boolean;
  has_password: boolean;
};

export const AUTH_STATE_CHANGE_EVENT = "bargdanesh-auth-state-change";

export function notifyAuthStateChanged() {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event(AUTH_STATE_CHANGE_EVENT));
  }
}

const API_BASE = "/api";
const UNSAFE_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);

type CsrfResponse = { csrfToken?: string };
type ApiErrorResponse = {
  detail?: string;
  non_field_errors?: string[];
  field_errors?: Record<string, string | string[]>;
  solution?: string;
};

export class ApiError extends Error {
  readonly status: number;
  readonly fieldErrors: Record<string, string[]>;
  readonly solution: string;

  constructor(message: string, status: number, fieldErrors: Record<string, string[]> = {}, solution = "") {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.fieldErrors = fieldErrors;
    this.solution = solution;
  }
}

function isEnglishInterface(): boolean {
  return typeof document !== "undefined" && document.documentElement.lang === "en";
}

async function getCsrfToken(): Promise<string> {
  const response = await fetch(API_BASE + "/csrf/", {
    method: "GET",
    credentials: "same-origin",
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(isEnglishInterface()
      ? "Could not obtain a security token. Please try again."
      : "دریافت مجوز امنیتی درخواست ناموفق بود. دوباره تلاش کنید.");
  }

  const data = (await response.json()) as CsrfResponse;
  if (!data.csrfToken) {
    throw new Error(isEnglishInterface()
      ? "The server did not return a valid security token."
      : "سرور توکن امنیتی معتبر ارسال نکرد.");
  }

  return data.csrfToken;
}

/**
 * Sends requests through the same-origin Next.js proxy.
 * The CSRF endpoint returns the masked token in JSON, so browser code never
 * needs to read a cookie belonging to the backend service.
 */
export async function api<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const normalizedPath = path.startsWith("/") ? path : "/" + path;
  const method = (init.method ?? "GET").toUpperCase();
  const headers = new Headers(init.headers);

  if (
    init.body !== undefined &&
    init.body !== null &&
    !(typeof FormData !== "undefined" && init.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  if (UNSAFE_METHODS.has(method)) {
    headers.set("X-CSRFToken", await getCsrfToken());
  }

  const response = await fetch(API_BASE + normalizedPath, {
    ...init,
    method,
    credentials: "same-origin",
    headers,
  });

  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as
      | ApiErrorResponse
      | null;
    const fieldErrors = Object.fromEntries(
      Object.entries(body?.field_errors || {}).map(([field, value]) => [
        field,
        Array.isArray(value) ? value.map(String) : [String(value)],
      ]),
    );
    const solution = body?.solution || (response.status === 401 || response.status === 403
      ? (isEnglishInterface() ? "Sign in again with an account that has the required administrator permission." : "دوباره با حسابی وارد شوید که دسترسی مدیریتی لازم را دارد.")
      : response.status === 409
        ? (isEnglishInterface() ? "Refresh the page and check whether this upload or record has already been completed." : "صفحه را تازه‌سازی کنید و بررسی کنید که آیا این بارگذاری یا ثبت قبلاً تکمیل شده است.")
        : response.status >= 500
          ? (isEnglishInterface() ? "The server could not complete the request. Wait briefly and retry; if it repeats, contact support with the time of the error." : "سرور نتوانست درخواست را تکمیل کند. کمی صبر کنید و دوباره تلاش کنید؛ اگر تکرار شد زمان خطا را به پشتیبانی بدهید.")
          : (isEnglishInterface() ? "Correct the highlighted field(s) and try again." : "فیلدهای مشخص‌شده را اصلاح کنید و دوباره تلاش کنید."));
    throw new ApiError(
      body?.detail || body?.non_field_errors?.[0] ||
        (isEnglishInterface() ? "The request failed. Check the details below." : "درخواست انجام نشد؛ جزئیات را بررسی کنید."),
      response.status, fieldErrors, solution,
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export const currentUser = () => api<User>("/auth/profile/");
