import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { RunSelector } from "@/components/selectors/catalogue-selectors";
import { renderWithProviders } from "@/test/render";

const RUN = {
  matching_run_id: "11111111-1111-4111-8111-111111111111",
  snapshot_id: "22222222-2222-4222-8222-222222222222",
  snapshot_reference: "northstar-january",
  ingestion_run_id: "33333333-3333-4333-8333-333333333333",
  canonicalization_run_id: "44444444-4444-4444-8444-444444444444",
  rule_version_id: "55555555-5555-4555-8555-555555555555",
  rule_version_label: "northstar-v1",
  rule_version_provisional_label: null,
  declared_boundaries: ["orders_to_payments"],
  run_status: "COMPLETED",
  started_at: "2026-12-31T10:00:00+00:00",
  finalized_at: "2026-12-31T11:00:00+00:00",
};

describe("searchable run selector", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("lets an operator select a run without typing a UUID", async () => {
    const onChange = vi.fn();
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo) => {
        const url = String(input);
        if (url.includes("/matching-runs")) {
          return new Response(
            JSON.stringify({
              items: [RUN],
              pagination: { limit: 50, offset: 0, total: 1, returned: 1 },
            }),
            { status: 200, headers: { "Content-Type": "application/json" } },
          );
        }
        return new Response("{}", { status: 200, headers: { "Content-Type": "application/json" } });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<RunSelector value="" onChange={onChange} />);
    await user.click(screen.getByRole("combobox", { name: "Select matching run" }));
    await user.click(await screen.findByRole("option", { name: /northstar-v1/ }));
    expect(onChange).toHaveBeenCalledWith(RUN.matching_run_id, RUN);
    expect(screen.queryByLabelText("Matching run ID")).not.toBeInTheDocument();
  });

  it("shows an empty state when the catalogue has no runs", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        new Response(JSON.stringify({ items: [], pagination: { limit: 50, offset: 0, total: 0, returned: 0 } }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<RunSelector value="" onChange={vi.fn()} />);
    await user.click(screen.getByRole("combobox", { name: "Select matching run" }));
    expect(await screen.findByText("No matching runs are available yet")).toBeInTheDocument();
  });

  it("shows an error state when the catalogue request fails", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        new Response(
          JSON.stringify({
            error: { code: "database_unavailable", message: "The database is unavailable.", correlation_id: "down" },
          }),
          { status: 503, headers: { "Content-Type": "application/json" } },
        ),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<RunSelector value="" onChange={vi.fn()} />);
    await user.click(screen.getByRole("combobox", { name: "Select matching run" }));
    expect(await screen.findByRole("alert")).toBeInTheDocument();
  });
});
