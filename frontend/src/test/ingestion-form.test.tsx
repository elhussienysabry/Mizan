import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { IngestionPage } from "@/features/ingestion/IngestionPage";
import { renderWithProviders } from "@/test/render";

describe("Ingestion form validation", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("rejects an empty directory before submission", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo) => {
        const url = String(input);
        if (url.includes("/system/metadata")) {
          return new Response(
            JSON.stringify({
              name: "MIZAN",
              version: "0.1.0",
              interface: "application-api",
              authentication: "not_implemented",
              bind_host: "127.0.0.1",
              cors_origins_configured: false,
              ingestion_root_configured: true,
              oq_006: "unresolved",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } },
          );
        }
        if (url.includes("/ingestion/sources")) {
          return new Response(JSON.stringify({ items: [] }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          });
        }
        return new Response(JSON.stringify({ items: [], pagination: { limit: 50, offset: 0, total: 0, returned: 0 } }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<IngestionPage />);
    expect(screen.getByRole("button", { name: "Review and ingest" })).toBeDisabled();
    await user.click(screen.getByRole("combobox", { name: "Select available input source" }));
    expect(await screen.findByText(/No permitted source directories/)).toBeInTheDocument();
  });
});
