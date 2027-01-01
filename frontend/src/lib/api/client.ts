import { ApiClientError, parseApiError } from "@/lib/api/errors";

export type RequestOptions = {
  method?: "GET" | "POST";
  body?: unknown;
  signal?: AbortSignal;
  timeoutMs?: number;
  acceptStatuses?: number[];
};

const DEFAULT_TIMEOUT_MS = 15_000;

export function apiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL?.trim();
  return configured ? configured.replace(/\/$/, "") : "";
}

function joinUrl(path: string): string {
  const base = apiBaseUrl();
  if (!path.startsWith("/")) {
    throw new Error("API paths must start with /.");
  }
  return `${base}${path}`;
}

async function readBody(response: Response): Promise<unknown> {
  const text = await response.text();
  if (!text) {
    return null;
  }
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return {
      error: { code: "invalid_response", message: "The API returned a non-JSON response." },
    };
  }
}

function isAbort(error: unknown): boolean {
  return error instanceof Error && error.name === "AbortError";
}

function shouldRetry(method: string, error: unknown): boolean {
  if (method !== "GET" || isAbort(error)) {
    return false;
  }
  if (error instanceof ApiClientError) {
    return error.status === 503;
  }
  return true;
}

async function once<T>(path: string, options: RequestOptions): Promise<T> {
  const timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS;
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), timeoutMs);
  const onAbort = () => controller.abort();
  options.signal?.addEventListener("abort", onAbort);

  try {
    const response = await fetch(joinUrl(path), {
      method: options.method ?? "GET",
      headers: {
        Accept: "application/json",
        ...(options.body !== undefined ? { "Content-Type": "application/json" } : {}),
      },
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: controller.signal,
    });
    const payload = await readBody(response);
    const accepted = options.acceptStatuses ?? [];
    if (!response.ok && !accepted.includes(response.status)) {
      throw parseApiError(response.status, payload);
    }
    return payload as T;
  } finally {
    window.clearTimeout(timeout);
    options.signal?.removeEventListener("abort", onAbort);
  }
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = options.method ?? "GET";
  try {
    return await once<T>(path, options);
  } catch (error) {
    if (!shouldRetry(method, error)) {
      throw error;
    }
    return once<T>(path, options);
  }
}

export function withQuery(
  path: string,
  query: Record<string, string | number | undefined | null>,
): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value === undefined || value === null || value === "") {
      continue;
    }
    params.set(key, String(value));
  }
  const encoded = params.toString();
  return encoded ? `${path}?${encoded}` : path;
}
