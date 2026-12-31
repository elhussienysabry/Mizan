import type { ApiErrorBody } from "@/lib/api/types";

export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;
  readonly correlationId: string;
  readonly details: Record<string, unknown> | undefined;

  constructor(options: {
    status: number;
    code: string;
    message: string;
    correlationId?: string;
    details?: Record<string, unknown>;
  }) {
    super(options.message);
    this.name = "ApiClientError";
    this.status = options.status;
    this.code = options.code;
    this.correlationId = options.correlationId ?? "";
    this.details = options.details;
  }
}

export function isApiErrorBody(value: unknown): value is ApiErrorBody {
  if (!value || typeof value !== "object") {
    return false;
  }
  const error = (value as { error?: unknown }).error;
  if (!error || typeof error !== "object") {
    return false;
  }
  const payload = error as Record<string, unknown>;
  return typeof payload.code === "string" && typeof payload.message === "string";
}

export function parseApiError(status: number, body: unknown): ApiClientError {
  if (isApiErrorBody(body)) {
    return new ApiClientError({
      status,
      code: body.error.code,
      message: body.error.message,
      correlationId: body.error.correlation_id,
      details: body.error.details,
    });
  }
  return new ApiClientError({
    status,
    code: status >= 500 ? "internal_failure" : "invalid_request",
    message: "The request could not be completed.",
  });
}

export function formatApiError(error: unknown): string {
  if (error instanceof ApiClientError) {
    const suffix = error.correlationId ? ` Correlation ID: ${error.correlationId}.` : "";
    return `${error.message}${suffix}`;
  }
  if (error instanceof Error && error.name === "AbortError") {
    return "The request was cancelled or timed out.";
  }
  if (error instanceof Error && error.message.endsWith("must be valid JSON.")) {
    return error.message;
  }
  return "The request could not be completed.";
}
