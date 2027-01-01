import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ChartFrame } from "@/components/charts/ChartFrame";
import { horizontalBarOption } from "@/components/charts/options";

describe("chart frame", () => {
  it("shows a loading state and an empty state without fabricating points", async () => {
    const { rerender } = render(
      <ChartFrame title="Matching-run activity" option={null} loading empty={false} />,
    );
    expect(screen.getByText("Loading Matching-run activity…")).toBeInTheDocument();
    rerender(
      <ChartFrame
        title="Matching-run activity"
        option={null}
        loading={false}
        empty
        emptyTitle="No matching runs with a start timestamp"
      />,
    );
    expect(await screen.findByText("No matching runs with a start timestamp")).toBeInTheDocument();
  });

  it("exposes keyboard filter chips from returned chart categories", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    render(
      <ChartFrame
        title="Matching-run status distribution"
        loading={false}
        empty={false}
        option={horizontalBarOption([{ name: "COMPLETED", value: 2 }], "runs")}
        onSelect={onSelect}
        selectLabel={(name) => (name === "COMPLETED" ? "Completed" : name)}
      />,
    );
    await user.click(screen.getByRole("button", { name: "Completed" }));
    expect(onSelect).toHaveBeenCalledWith("COMPLETED");
  });
});
