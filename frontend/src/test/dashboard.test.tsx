import { screen } from "@testing-library/react";
import { DashboardPage } from "@/features/dashboard/DashboardPage";
import { renderWithProviders } from "@/test/render";

function json(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("Dashboard", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("shows API-provided counts and loading then success states", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo) => {
        const url = String(input);
        if (url.includes("/health/live")) return json({ status: "live" });
        if (url.includes("/health/ready")) {
          return json({ status: "ready", database: { healthy: true } });
        }
        if (url.includes("/system/metadata")) {
          return json({
            name: "MIZAN",
            version: "0.1.0",
            interface: "application-api",
            authentication: "not_implemented",
            bind_host: "127.0.0.1",
            cors_origins_configured: false,
            ingestion_root_configured: true,
            oq_006: "unresolved",
          });
        }
        if (url.includes("/system/operational-status")) {
          return json({
            database_healthy: true,
            open_ingestion_run_count: 0,
            open_canonicalization_run_count: 0,
            open_matching_run_count: 1,
            automatic_retry: false,
            automatic_resume: false,
            interrupted_run_detection: "operator_inspection",
            open_run_notice: "This run has no terminal status.",
          });
        }
        if (url.includes("/exceptions")) {
          return json({ items: [], pagination: { limit: 1, offset: 0, total: 4, returned: 0 }, summary: { exceptions_total: 4 } });
        }
        if (url.includes("/stage-outcomes")) {
          return json({ items: [], pagination: { limit: 1, offset: 0, total: 2, returned: 0 } });
        }
        if (url.includes("/technical-conditions")) {
          return json({ items: [], pagination: { limit: 1, offset: 0, total: 1, returned: 0 } });
        }
        if (url.includes("/matching-runs")) {
          return json({ items: [], pagination: { limit: 8, offset: 0, total: 0, returned: 0 } });
        }
        if (url.includes("/ingestion/runs")) {
          return json({ items: [], pagination: { limit: 8, offset: 0, total: 0, returned: 0 } });
        }
        return json({ error: { code: "missing_resource", message: "missing", correlation_id: "x" } }, 404);
      }),
    );

    renderWithProviders(<DashboardPage />);
    expect(screen.getByText(/Checking API health/)).toBeInTheDocument();
    expect(await screen.findByText("Live")).toBeInTheDocument();
    expect(await screen.findByText("Open matching runs")).toBeInTheDocument();
    expect((await screen.findAllByText("1")).length).toBeGreaterThan(0);
    expect((await screen.findAllByText("4")).length).toBeGreaterThan(0);
    expect(screen.getByText(/Choose a matching run by rule name/)).toBeInTheDocument();
  });

  it("shows an error state when the API is unavailable", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        json(
          {
            error: {
              code: "database_unavailable",
              message: "The database is unavailable.",
              correlation_id: "down",
            },
          },
          503,
        ),
      ),
    );
    renderWithProviders(<DashboardPage />);
    expect((await screen.findAllByRole("alert")).length).toBeGreaterThan(0);
  });
});
