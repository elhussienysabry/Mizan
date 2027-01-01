import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MatchingRunsPage } from "@/features/matching-runs/MatchingRunsPage";
import { renderWithProviders } from "@/test/render";

describe("matching run lifecycle UI", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("disables execute and finalize when a loaded run is not RUNNING", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo) => {
        const url = String(input);
        if (url.includes("/matching-runs?") || url.endsWith("/matching-runs")) {
          return new Response(
            JSON.stringify({
              items: [
                {
                  matching_run_id: "11111111-1111-4111-8111-111111111111",
                  snapshot_id: "22222222-2222-4222-8222-222222222222",
                  snapshot_reference: "lifecycle",
                  ingestion_run_id: "33333333-3333-4333-8333-333333333333",
                  canonicalization_run_id: "44444444-4444-4444-8444-444444444444",
                  rule_version_id: "55555555-5555-4555-8555-555555555555",
                  rule_version_label: "v1",
                  rule_version_provisional_label: null,
                  declared_boundaries: ["orders_to_payments"],
                  run_status: "COMPLETED",
                  started_at: "2026-12-31T00:00:00+00:00",
                  finalized_at: "2026-12-31T01:00:00+00:00",
                },
              ],
              pagination: { limit: 50, offset: 0, total: 1, returned: 1 },
            }),
            { status: 200, headers: { "Content-Type": "application/json" } },
          );
        }
        if (url.includes("/matching-runs/")) {
          return new Response(
            JSON.stringify({
              matching_run_id: "11111111-1111-4111-8111-111111111111",
              snapshot_id: "22222222-2222-4222-8222-222222222222",
              ingestion_run_id: "33333333-3333-4333-8333-333333333333",
              canonicalization_run_id: "44444444-4444-4444-8444-444444444444",
              rule_version_id: "55555555-5555-4555-8555-555555555555",
              rule_version_label: "v1",
              declared_boundaries: ["orders_to_payments"],
              run_status: "COMPLETED",
              started_at: "2026-12-31T00:00:00+00:00",
              finalized_at: "2026-12-31T01:00:00+00:00",
              limitation_context: null,
              engine_evaluated_outcome_count: 1,
              caller_declared_outcome_count: 1,
              confirmed_match_count: 1,
            }),
            { status: 200, headers: { "Content-Type": "application/json" } },
          );
        }
        return new Response("{}", { status: 200, headers: { "Content-Type": "application/json" } });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<MatchingRunsPage />);
    await user.click(screen.getAllByRole("combobox", { name: "Select matching run" })[0]);
    await user.click(await screen.findByRole("option", { name: /v1/ }));
    expect((await screen.findAllByText("Completed")).length).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: "Execute matching" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Finalize without execute" })).toBeDisabled();
    expect(screen.getByText(/engine-evaluated only/)).toBeInTheDocument();
  });
});
