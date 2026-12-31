import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MatchingRunsPage } from "@/features/matching-runs/MatchingRunsPage";
import { renderWithProviders } from "@/test/render";

const RUN_ID = "11111111-1111-4111-8111-111111111111";

function json(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

const OPEN_RUN = {
  matching_run_id: RUN_ID,
  snapshot_id: "22222222-2222-4222-8222-222222222222",
  snapshot_reference: "open-batch",
  ingestion_run_id: "33333333-3333-4333-8333-333333333333",
  canonicalization_run_id: "44444444-4444-4444-8444-444444444444",
  rule_version_id: "55555555-5555-4555-8555-555555555555",
  rule_version_label: "open-v1",
  rule_version_provisional_label: null,
  declared_boundaries: ["orders_to_payments"],
  run_status: "RUNNING",
  started_at: "2026-12-31T00:00:00+00:00",
  finalized_at: null,
};

describe("matching execute without finalize", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("executes an open run without finalizing so packets can still be recorded", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo, init?: RequestInit) => {
      const url = String(input);
      if (url.includes("/matching-rule-versions")) {
        return json({ items: [], pagination: { limit: 50, offset: 0, total: 0, returned: 0 } });
      }
      if (url.includes("/ingestion/runs")) {
        return json({ items: [], pagination: { limit: 50, offset: 0, total: 0, returned: 0 } });
      }
      if (url.includes("/matching-runs?") || url.endsWith("/matching-runs")) {
        return json({
          items: [OPEN_RUN],
          pagination: { limit: 50, offset: 0, total: 1, returned: 1 },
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
              recorded_at: "2026-12-31T00:10:00+00:00",
              evidence_packet_id: null,
            },
          ],
          pagination: { limit: 50, offset: 0, total: 1, returned: 1 },
          engine_evaluated_outcome_count: 1,
          caller_declared_outcome_count: 0,
          confirmed_match_count: 1,
        });
      }
      if (url.includes("/execute")) {
        expect(JSON.parse(String(init?.body))).toEqual({ finalize: false });
        return json({
          matching_run_id: RUN_ID,
          rule_version_id: OPEN_RUN.rule_version_id,
          run_status: "RUNNING",
          summary: {},
        });
      }
      if (url.includes("/matching-runs/")) {
        return json({
          ...OPEN_RUN,
          limitation_context: null,
          engine_evaluated_outcome_count: 1,
          caller_declared_outcome_count: 0,
          confirmed_match_count: 1,
        });
      }
      return json({});
    });
    vi.stubGlobal("fetch", fetchMock);

    const user = userEvent.setup();
    renderWithProviders(<MatchingRunsPage />);
    await user.click(screen.getAllByRole("combobox", { name: "Select matching run" })[0]);
    await user.click(await screen.findByRole("option", { name: /open-v1/ }));
    expect(await screen.findByRole("button", { name: "Execute matching" })).toBeEnabled();
    await user.click(screen.getByRole("button", { name: "Execute matching" }));
    await user.click(await screen.findByRole("button", { name: "Execute" }));
    expect(await screen.findByText(/run remains open/i)).toBeInTheDocument();
    expect(screen.getByText("Confirmed Match")).toBeInTheDocument();
  });
});
