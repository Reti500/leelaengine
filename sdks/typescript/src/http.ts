import {
  LeelaApiError,
  LeelaAuthError,
  LeelaQuotaError,
  LeelaRateLimitError,
  LeelaValidationError,
} from "./errors.js";
import type { FetchLike, RequestOptions } from "./types.js";

export const DEFAULT_BASE_URL = "https://leela.softwaregambit.com";
export const DEFAULT_TIMEOUT_MS = 60_000;

export interface HttpTransportConfig {
  baseUrl: string;
  timeoutMs: number;
  fetchImpl: FetchLike;
  defaultHeaders: Record<string, string>;
}

export function normalizeBaseUrl(raw?: string): string {
  return (raw?.trim() || DEFAULT_BASE_URL).replace(/\/+$/, "");
}

export function resolveFetch(customFetch?: FetchLike): FetchLike {
  if (customFetch) return customFetch;
  if (typeof globalThis.fetch === "function") {
    return globalThis.fetch.bind(globalThis);
  }
  throw new Error(
    "Global fetch is not available in this runtime. Use Node.js 18+ or pass a custom `fetch` option."
  );
}

function buildAbortSignal(
  timeoutMs: number,
  externalSignal?: AbortSignal
): { signal: AbortSignal | undefined; cleanup: () => void } {
  const controller = new AbortController();
  let timeoutId: ReturnType<typeof setTimeout> | undefined;

  const onExternalAbort = () => {
    controller.abort(externalSignal?.reason);
  };

  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort(externalSignal.reason);
    } else {
      externalSignal.addEventListener("abort", onExternalAbort, { once: true });
    }
  }

  if (timeoutMs > 0) {
    timeoutId = setTimeout(() => {
      controller.abort(new DOMException(`Request timed out after ${timeoutMs}ms`, "TimeoutError"));
    }, timeoutMs);
  }

  const cleanup = () => {
    if (timeoutId !== undefined) clearTimeout(timeoutId);
    if (externalSignal) {
      externalSignal.removeEventListener("abort", onExternalAbort);
    }
  };

  return { signal: controller.signal, cleanup };
}

function parseRetryAfter(headerValue: string | null): number | undefined {
  if (!headerValue) return undefined;
  const trimmed = headerValue.trim();
  const numeric = Number(trimmed);
  if (Number.isFinite(numeric) && numeric >= 0) {
    return numeric;
  }
  return undefined;
}

async function throwForHttpError(response: Response): Promise<never> {
  const requestId = response.headers.get("x-request-id") ?? undefined;
  const contentType = response.headers.get("content-type") ?? "";
  let details: unknown;
  let message = `HTTP ${response.status} ${response.statusText}`.trim();
  let code: string | undefined;

  if (contentType.includes("application/json")) {
    try {
      const json = (await response.json()) as Record<string, unknown>;
      details = json;
      if (typeof json.detail === "string") {
        message = json.detail;
      } else if (typeof json.message === "string") {
        message = json.message;
      } else if (typeof json.error === "string") {
        message = json.error;
      } else if (json.detail !== undefined) {
        message = JSON.stringify(json.detail);
      }
      if (typeof json.code === "string") {
        code = json.code;
      }
    } catch {
      // Keep fallback message
    }
  } else {
    const text = await response.text().catch(() => "");
    if (text.trim()) {
      message = text.trim().slice(0, 500);
      details = text.trim();
    }
  }

  const init = { status: response.status, message, code, details, requestId };

  if (response.status === 401 || response.status === 403) {
    throw new LeelaAuthError(init);
  }
  if (response.status === 402) {
    throw new LeelaQuotaError(init);
  }
  if (response.status === 429) {
    throw new LeelaRateLimitError({
      ...init,
      retryAfterSeconds: parseRetryAfter(response.headers.get("retry-after")),
    });
  }
  if (response.status === 400 || response.status === 422) {
    throw new LeelaValidationError(init);
  }
  throw new LeelaApiError(init);
}

export interface InternalRequestInit {
  method: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  path: string;
  body?: unknown;
  query?: Record<string, string | number | boolean | undefined>;
  accept?: string;
  options?: RequestOptions;
}

export function buildUrl(
  baseUrl: string,
  path: string,
  query?: Record<string, string | number | boolean | undefined>
): string {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const url = new URL(`${baseUrl}${normalizedPath}`);
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined) {
        url.searchParams.set(key, String(value));
      }
    }
  }
  return url.toString();
}

export async function requestRaw(
  config: HttpTransportConfig,
  init: InternalRequestInit
): Promise<{ response: Response; cleanup: () => void }> {
  const timeoutMs = init.options?.timeoutMs ?? config.timeoutMs;
  const { signal, cleanup } = buildAbortSignal(timeoutMs, init.options?.signal);

  const headers: Record<string, string> = {
    Accept: init.accept ?? "application/json",
    ...config.defaultHeaders,
    ...init.options?.headers,
  };

  let body: string | undefined;
  if (init.body !== undefined) {
    headers["Content-Type"] = headers["Content-Type"] ?? "application/json";
    body = JSON.stringify(init.body);
  }

  try {
    const response = await config.fetchImpl(
      buildUrl(config.baseUrl, init.path, init.query),
      {
        method: init.method,
        headers,
        body,
        signal,
      }
    );

    if (!response.ok) {
      cleanup();
      await throwForHttpError(response);
    }

    return { response, cleanup };
  } catch (err) {
    cleanup();
    throw err;
  }
}

export async function requestJson<T>(
  config: HttpTransportConfig,
  init: InternalRequestInit
): Promise<T> {
  const { response, cleanup } = await requestRaw(config, init);
  try {
    if (response.status === 204) {
      return undefined as T;
    }
    return (await response.json()) as T;
  } finally {
    cleanup();
  }
}
