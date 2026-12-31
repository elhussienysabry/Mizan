import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { FilterChips } from "@/components/ui/filter-chips";

describe("filter chips", () => {
  it("clears an active filter from the chip control", async () => {
    const user = userEvent.setup();
    const onClear = vi.fn();
    render(<FilterChips items={[{ id: "status", label: "Status: Completed", onClear }]} />);
    await user.click(screen.getByRole("button", { name: /Status: Completed/ }));
    expect(onClear).toHaveBeenCalled();
  });
});
