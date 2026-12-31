import { formatApiError, parseApiError } from "@/lib/api/errors";

describe("API error parsing", () => {
  it("reads the stable error envelope", () => {
    const error = parseApiError(404, {
      error: {
        code: "missing_resource",
        message: "matching run not found",
        correlation_id: "abc",
      },
    });
    expect(error.code).toBe("missing_resource");
    expect(error.message).toBe("matching run not found");
    expect(formatApiError(error)).toContain("Correlation ID: abc");
  });

  it("hides unexpected internals behind a generic message", () => {
    const error = parseApiError(500, { traceback: "secret" });
    expect(error.message).toBe("The request could not be completed.");
  });
});
