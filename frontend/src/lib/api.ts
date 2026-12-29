import { getCurrentLang } from "@/lib/i18n";

export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "/api/v1";

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("app_access_token");
}

/** Only the short-lived token is kept here. The one that renews it is in a cookie that no script can read (SEC-03). */
export function setTokens(access: string) {
  if (typeof window === "undefined") return;
  localStorage.setItem("app_access_token", access);
  localStorage.removeItem("app_refresh_token"); // left by earlier versions
}

export function clearTokens() {
  if (typeof window === "undefined") return;
  localStorage.removeItem("app_access_token");
  localStorage.removeItem("app_refresh_token");
}

export interface FieldError {
  field: string;
  message_en?: string;
  message_km?: string;
}

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details?: unknown
  ) {
    super(message);
  }
  /** Names of the fields that the server refused. */
  get fields(): FieldError[] {
    return Array.isArray(this.details) ? (this.details as FieldError[]).filter((d) => d && typeof d.field === "string") : [];
  }
}

let renewing: Promise<boolean> | null = null;

/** One renewal at a time: each refresh token works once, so parallel requests share the answer. */
function renew(): Promise<boolean> {
  renewing ??= (async () => {
    const proof = /(?:^|; )mbl_csrf=([^;]+)/.exec(document.cookie)?.[1];
    if (!proof) return false;
    try {
      const res = await fetch(`${API_BASE}/auth/refresh`, {
        method: "POST",
        headers: { "X-CSRF-Token": proof },
      });
      if (!res.ok) return false;
      const json = await res.json();
      setTokens(json.data.access_token);
      return true;
    } catch {
      return false;
    }
  })().finally(() => {
    renewing = null;
  });
  return renewing;
}

let askForCode: (() => Promise<boolean>) | null = null;
/** The dialog that asks for the authenticator code when an approval or an export needs it (FR-152). */
export function onStepUp(ask: (() => Promise<boolean>) | null) {
  askForCode = ask;
}

async function errorOf(res: Response): Promise<ApiError> {
  const json = await res.json().catch(() => null);
  const err = json?.error ?? {};
  const message = (getCurrentLang() === "km" && err.message_km) || err.message;
  return new ApiError(res.status, err.code || "ERR_API", message || (getCurrentLang() === "km" ? "សំណើមិនបានសម្រេច។ សូមព្យាយាមម្តងទៀត។" : `The server did not answer as expected (${res.status}). Please try again.`), err.details);
}

/** Sends one request with the session. Renews the session or asks for the authenticator code when the server wants that, then tries again. */
async function send(path: string, options: RequestInit = {}): Promise<Response> {
  const go = () => {
    const headers = new Headers(options.headers || {});
    const token = getAccessToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
    if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
    return fetch(`${API_BASE}${path}`, { ...options, headers });
  };
  let res: Response;
  try {
    res = await go();
    if (res.status === 401 && !path.startsWith("/auth/login") && !path.startsWith("/auth/sso")) {
      if (await renew()) res = await go();
      if (res.status === 401) {
        const had = getAccessToken();
        clearTokens();
        if (had && window.location.pathname !== "/login") window.location.href = "/login";
      }
    }
    if (res.status === 403 && askForCode) {
      const code = (await res.clone().json().catch(() => null))?.error?.code;
      if (code === "STEP_UP_REQUIRED" && (await askForCode())) res = await go();
    }
  } catch {
    throw new ApiError(0, "ERR_NETWORK", getCurrentLang() === "km" ? "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេបានទេ។ សូមពិនិត្យបណ្តាញរបស់អ្នក។" : "The server cannot be reached. Check your network and try again.");
  }
  if (!res.ok) throw await errorOf(res);
  return res;
}

export async function apiFetch<T = unknown>(path: string, options: RequestInit = {}): Promise<T> {
  const json = await (await send(path, options)).json();
  return (json.data !== undefined ? json.data : json) as T;
}

/** A change that is safe to repeat: the server does the work of one key only once. */
export async function apiChange<T = unknown>(method: "POST" | "PATCH", path: string, body: unknown, key: string): Promise<T> {
  return apiFetch<T>(path, { method, body: JSON.stringify(body), headers: { "Idempotency-Key": key } });
}

export function newKey(): string {
  // randomUUID exists only on https and localhost
  return globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

export async function fetchBlob(path: string): Promise<Blob> {
  return (await send(path)).blob();
}

export async function downloadFile(path: string, filename: string) {
  const url = URL.createObjectURL(await fetchBlob(path));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

export interface PageMeta {
  page: number;
  page_size: number;
  total: number;
}

/** For server-paginated list endpoints that return { data, meta } (see backend services/common.paginate). */
export async function apiFetchPage<T = unknown>(path: string): Promise<{ data: T[]; meta: PageMeta }> {
  const json = await (await send(path)).json();
  return { data: (json.data ?? []) as T[], meta: (json.meta ?? { page: 1, page_size: 25, total: (json.data ?? []).length }) as PageMeta };
}
