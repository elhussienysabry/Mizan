import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ComparisonPage } from "@/features/run-comparison/ComparisonPage";
import { ExceptionsPage } from "@/features/exceptions/ExceptionsPage";
import { IngestionPage } from "@/features/ingestion/IngestionPage";
import { MatchingRunsPage } from "@/features/matching-runs/MatchingRunsPage";
import { renderWithProviders } from "@/test/render";

function json(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

const RUN = {
  matching_run_id: "11111111-1111-4111-8111-111111111111",
  snapshot_id: "22222222-2222-4222-8222-222222222222",
  snapshot_reference: "operator-batch",
  ingestion_run_id: "33333333-3333-4333-8333-333333333333",
  canonicalization_run_id: "44444444-4444-4444-8444-444444444444",
  rule_version_id: "55555555-5555-4555-8555-555555555555",
  rule_version_label: "operator-v1",
  rule_version_provisional_label: null,
  declared_boundaries: ["orders_to_payments"],
  run_status: "COMPLETED",
  started_at: "2026-12-31T10:00:00+00:00",
  finalized_at: "2026-12-31T11:00:00+00:00",
};

function catalogueFetch(url: string) {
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
  if (url.includes("/ingestion/sources")) {
    return json({
      items: [
        {
          relative_path: "normal",
          file_count: 2,
          file_names: ["orders.csv", "payments.csv"],
        },
      ],
    });
  }
  if (url.includes("/matching-rule-versions")) {
    return json({
      items: [
        {
          rule_version_id: RUN.rule_version_id,
          version_label: "operator-v1",
          configuration_format_version: "1",
          provisional_label: null,
          declared_at: "2026-12-31T09:00:00+00:00",
          scopes: [
            {
              scope_id: "northstar",
              gateway_id: "gateway-a",
              bank_account_reference: "bank-a",
              source_files: [],
            },
          ],
        },
      ],
      pagination: { limit: 50, offset: 0, total: 1, returned: 1 },
    });
  }
  if (url.includes("/matching-runs")) {
    return json({ items: [RUN], pagination: { limit: 50, offset: 0, total: 1, returned: 1 } });
  }
  if (url.includes("/ingestion/runs")) {
    return json({
      items: [
        {
          run_id: RUN.ingestion_run_id,
          snapshot_id: RUN.snapshot_id,
          rule_version_id: RUN.rule_version_id,
          started_at: RUN.started_at,
          run_status: "finalized",
          finalized_at: RUN.finalized_at,
          snapshot_reference: "operator-batch",
          rule_version_label: "ingestion-validation-1",
        },
      ],
      pagination: { limit: 50, offset: 0, total: 1, returned: 1 },
    });
  }
  if (url.includes("/canonicalization/runs")) {
    return json({
      items: [
        {
          canonicalization_run_id: RUN.canonicalization_run_id,
          ingestion_run_id: RUN.ingestion_run_id,
          mapping_version_id: null,
          started_at: RUN.started_at,
          run_status: "COMPLETED",
          finalized_at: RUN.finalized_at,
        },
      ],
      pagination: { limit: 50, offset: 0, total: 1, returned: 1 },
    });
  }
  if (url.includes("/comparisons")) {
    return json({ items: [], pagination: { limit: 50, offset: 0, total: 0, returned: 0 } });
  }
  if (url.includes("/exceptions")) {
    return json({
      items: [],
      pagination: { limit: 50, offset: 0, total: 0, returned: 0 },
      summary: { exceptions_total: 0 },
    });
  }
  return json({});
}

describe("operator workflows without UUID entry", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    sessionStorage.clear();
  });

  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo) => catalogueFetch(String(input))),
    );
  });

  it("lets an operator ingest from a listed source without typing a path or UUID", async () => {
    const user = userEvent.setup();
    renderWithProviders(<IngestionPage />);
    expect(screen.queryByLabelText(/source directory/i)).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/ingestion run id/i)).not.toBeInTheDocument();
    await user.click(screen.getByRole("combobox", { name: "Select available input source" }));
    await user.click(await screen.findByRole("option", { name: /normal/ }));
    expect(await screen.findByText("Detected files")).toBeInTheDocument();
    expect(screen.getByText("orders.csv")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Review and ingest" })).toBeEnabled();
  });

  it("lets an operator create a matching run from readable selectors", async () => {
    const user = userEvent.setup();
    renderWithProviders(<MatchingRunsPage />);
    expect(screen.queryByLabelText("Rule version ID")).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Matching run ID")).not.toBeInTheDocument();
    await user.click(screen.getByRole("combobox", { name: "Select reconciliation rules" }));
    await user.click(await screen.findByRole("option", { name: /operator-v1/ }));
    await user.click(screen.getByRole("combobox", { name: "Select finalized ingestion batch" }));
    await user.click(await screen.findByRole("option", { name: /operator-batch/ }));
    expect(await screen.findByText("Rules: operator-v1")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Create run" })).toBeEnabled();
  });

  it("lets an operator compare runs from searchable selectors", async () => {
    const user = userEvent.setup();
    renderWithProviders(<ComparisonPage />);
    expect(screen.queryByLabelText(/UUID/i)).not.toBeInTheDocument();
    await user.click(screen.getByRole("combobox", { name: "Select first matching run" }));
    await user.click(within(await screen.findByRole("listbox")).getByRole("option", { name: /operator-v1/ }));
    await user.click(screen.getByRole("combobox", { name: "Select second matching run" }));
    await user.click(within(await screen.findByRole("listbox")).getByRole("option", { name: /operator-v1/ }));
    expect(await screen.findByText(/First run: operator-v1/)).toBeInTheDocument();
    expect(await screen.findByText("Choose two different matching runs.")).toBeInTheDocument();
  });

  it("lets an operator browse exceptions without typing an identifier", async () => {
    renderWithProviders(<ExceptionsPage />);
    expect(screen.getByRole("combobox", { name: "Filter by matching run" })).toBeInTheDocument();
    expect(screen.queryByLabelText("Exception ID")).not.toBeInTheDocument();
    expect(await screen.findByText("No exceptions match this query")).toBeInTheDocument();
  });
});
