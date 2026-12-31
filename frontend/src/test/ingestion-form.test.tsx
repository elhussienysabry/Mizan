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
      vi.fn().mockResolvedValue(
        new Response(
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
        ),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<IngestionPage />);
    await user.click(screen.getByRole("button", { name: "Review and ingest" }));
    expect(await screen.findByText(/Enter a directory relative/)).toBeInTheDocument();
  });
});
