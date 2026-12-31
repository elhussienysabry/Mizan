import { apiRequest } from "@/lib/api/client";
import { ApiClientError } from "@/lib/api/errors";

describe("API client", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("returns parsed JSON for a successful GET", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ status: "live" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );
    await expect(apiRequest("/health/live")).resolves.toEqual({ status: "live" });
  });

  it("does not retry financial mutations", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          error: { code: "invalid_lifecycle", message: "run is not RUNNING", correlation_id: "c1" },
        }),
        { status: 409, headers: { "Content-Type": "application/json" } },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);
    await expect(
      apiRequest("/matching-runs/11111111-1111-4111-8111-111111111111/execute", {
        method: "POST",
        body: { finalize: true },
      }),
    ).rejects.toBeInstanceOf(ApiClientError);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("retries a read once after HTTP 503", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            error: { code: "database_unavailable", message: "The database is unavailable.", correlation_id: "c2" },
          }),
          { status: 503, headers: { "Content-Type": "application/json" } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ healthy: true }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      );
    vi.stubGlobal("fetch", fetchMock);
    await expect(apiRequest("/health/database")).resolves.toEqual({ healthy: true });
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});
