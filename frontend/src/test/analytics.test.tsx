import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AnalyticsPage } from "@/features/analytics/AnalyticsPage";
import { renderWithProviders } from "@/test/render";

const RUN_ID = "3c9d37f1-e4d5-4e98-adc8-799b2d24d8da";

function json(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("Analytics dashboard", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    sessionStorage.clear();
  });

  it("shows API-backed metrics and keeps caller-declared matches out of confirmed counts", async () => {
    const user = userEvent.setup();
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
                rule_version_label: "api-matching-v1",
                rule_version_provisional_label: null,
                declared_boundaries: ["orders_to_payments"],
                run_status: "COMPLETED",
                started_at: "2026-12-31T19:11:46+02:00",
                finalized_at: "2026-12-31T19:12:00+02:00",
              },
            ],
            pagination: { limit: 200, offset: 0, total: 1, returned: 1 },
          });
        }
        if (url.includes("/ingestion/runs")) {
          return json({ items: [], pagination: { limit: 200, offset: 0, total: 0, returned: 0 } });
        }
        if (url.includes("/exceptions")) {
          return json({
            items: [],
            pagination: { limit: 1, offset: 0, total: 0, returned: 0 },
            summary: { exceptions_total: 0 },
          });
        }
        if (url.includes("/stage-outcomes")) {
          return json({
            items: [
              {
                stage_outcome_id: "stage-1",
                matching_run_id: RUN_ID,
                stage_name: "matching_evaluation",
                subject_target_id: "subject",
                processing_outcome: "processed",
                reason_code: null,
                unresolved_marker: null,
                recorded_at: "2026-12-31T19:14:38+02:00",
              },
            ],
            pagination: { limit: 1, offset: 0, total: 1, returned: 1 },
          });
        }
        if (url.includes("/technical-conditions")) {
          return json({ items: [], pagination: { limit: 1, offset: 0, total: 0, returned: 0 } });
        }
        if (url.includes(`/matching-runs/${RUN_ID}/result`)) {
          return json({
            run: {
              matching_run_id: RUN_ID,
              snapshot_id: "26ae7a61-a581-49c3-b939-d9ca3a97642b",
              ingestion_run_id: "0679f943-8d73-4419-b8ae-7ed84fe1ef06",
              canonicalization_run_id: "8300a818-e873-4cca-9286-40ce8727c1a9",
              rule_version_id: "33de80bc-bfb7-410c-bfcb-c870cb68120c",
              rule_version_label: "ui-matching-v1",
              declared_boundaries: ["orders_to_payments"],
              run_status: "COMPLETED",
              started_at: "2026-12-31T19:11:29+02:00",
              finalized_at: "2026-12-31T19:11:46+02:00",
              limitation_context: null,
              engine_evaluated_outcome_count: 1,
              caller_declared_outcome_count: 1,
              confirmed_match_count: 1,
            },
            units: [
              {
                comparison_unit_id: "unit-1",
                matching_run_id: RUN_ID,
                boundary: "orders_to_payments",
                composition: "pair",
                eligibility: "Eligible",
                eligibility_basis: null,
                recorded_at: "2026-12-31T19:11:46+02:00",
                members: [],
              },
            ],
            outcomes: [
              {
                boundary_outcome_id: "out-1",
                matching_run_id: RUN_ID,
                comparison_unit_id: "unit-1",
                boundary: "orders_to_payments",
                disposition: "Confirmed Match",
                disposition_provenance: "engine_evaluated",
                reason_code: null,
                unresolved_marker: null,
                recorded_at: "2026-12-31T19:11:46+02:00",
                evidence_packet_id: null,
              },
              {
                boundary_outcome_id: "out-2",
                matching_run_id: RUN_ID,
                comparison_unit_id: "unit-2",
                boundary: "orders_to_payments",
                disposition: "Confirmed Match",
                disposition_provenance: "caller_declared",
                reason_code: null,
                unresolved_marker: null,
                recorded_at: "2026-12-31T19:11:46+02:00",
                evidence_packet_id: null,
              },
            ],
            financial_conditions: [],
            technical_conditions: [],
            stage_outcomes: [
              {
                stage_outcome_id: "stage-1",
                matching_run_id: RUN_ID,
                stage_name: "matching_evaluation",
                subject_target_id: "subject",
                processing_outcome: "processed",
                reason_code: null,
                unresolved_marker: null,
                recorded_at: "2026-12-31T19:14:38+02:00",
              },
            ],
            exceptions: [],
            eligibility_counts: { orders_to_payments: { Eligible: 1 } },
          });
        }
        return json({ error: { code: "missing_resource", message: "missing", correlation_id: "x" } }, 404);
      }),
    );

    renderWithProviders(<AnalyticsPage />);
    expect(screen.getByText(/Amount totals are not shown/)).toBeInTheDocument();
    await user.click(screen.getByRole("combobox", { name: "Select matching run" }));
    await user.click(await screen.findByRole("option", { name: /api-matching-v1/ }));
    expect(await screen.findByText("1 (engine-evaluated only)")).toBeInTheDocument();
    expect(screen.getByText("API confirmed_match_count for the selected run")).toBeInTheDocument();
    expect(screen.getByText("No financial conditions recorded for this filter")).toBeInTheDocument();
    expect(screen.getAllByText(/caller_declared/).length).toBeGreaterThan(0);
    expect(screen.queryByLabelText("Matching run ID")).not.toBeInTheDocument();
  });
});
