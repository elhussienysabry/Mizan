import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ResultsPage } from "@/features/results/ResultsPage";
import { renderWithProviders } from "@/test/render";

const RUN_ID = "11111111-1111-4111-8111-111111111111";

function json(data: unknown) {
  return new Response(JSON.stringify(data), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

describe("matching results provenance", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("shows caller-declared outcomes separately from engine-evaluated matches", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo) => {
        const url = String(input);
        if (url.includes("/matching-runs?") || url.endsWith("/matching-runs")) {
          return json({
            items: [
              {
                matching_run_id: RUN_ID,
                snapshot_id: "22222222-2222-4222-8222-222222222222",
                snapshot_reference: "api-pipeline",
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
          });
        }
        if (url.includes("/result")) {
          return json({
            run: {
              matching_run_id: RUN_ID,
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
            },
            units: [],
            outcomes: [],
            financial_conditions: [],
            technical_conditions: [],
            stage_outcomes: [],
            exceptions: [],
            eligibility_counts: { orders_to_payments: { Eligible: 1 } },
          });
        }
        if (url.includes("/outcomes")) {
          return json({
            matching_run_id: RUN_ID,
            items: [
              {
                boundary_outcome_id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
                matching_run_id: RUN_ID,
                comparison_unit_id: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
                boundary: "orders_to_payments",
                disposition: "Confirmed Match",
                disposition_provenance: "engine_evaluated",
                reason_code: null,
                unresolved_marker: null,
                recorded_at: "2026-12-31T00:00:00+00:00",
                evidence_packet_id: "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
              },
              {
                boundary_outcome_id: "dddddddd-dddd-4ddd-8ddd-dddddddddddd",
                matching_run_id: RUN_ID,
                comparison_unit_id: "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee",
                boundary: "orders_to_payments",
                disposition: "Confirmed Match",
                disposition_provenance: "caller_declared",
                reason_code: null,
                unresolved_marker: null,
                recorded_at: "2026-12-31T00:00:00+00:00",
                evidence_packet_id: null,
              },
            ],
            pagination: { limit: 50, offset: 0, total: 2, returned: 2 },
            engine_evaluated_outcome_count: 1,
            caller_declared_outcome_count: 1,
            confirmed_match_count: 1,
          });
        }
        if (
          url.includes("/units") ||
          url.includes("/financial-conditions") ||
          url.includes("/evidence-packets")
        ) {
          return json({
            matching_run_id: RUN_ID,
            items: [],
            pagination: { limit: 50, offset: 0, total: 0, returned: 0 },
          });
        }
        return json({});
      }),
    );

    const user = userEvent.setup();
    renderWithProviders(<ResultsPage />);
    await user.click(screen.getByRole("combobox", { name: "Select matching run" }));
    await user.click(await screen.findByRole("option", { name: /v1/ }));
    expect(await screen.findByRole("heading", { name: "Engine-evaluated outcomes" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Caller-declared outcomes" })).toBeInTheDocument();
    expect(screen.getByText(/engine-evaluated Confirmed Match only/)).toBeInTheDocument();
    expect(screen.getAllByText("Confirmed Match")).toHaveLength(2);
    expect(screen.getByText("Engine-evaluated (engine_evaluated)")).toBeInTheDocument();
    expect(screen.getByText("Caller-declared (caller_declared)")).toBeInTheDocument();
    expect(screen.queryByLabelText("Matching run ID")).not.toBeInTheDocument();
  });
});
