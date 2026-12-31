import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { PaginationBar } from "@/components/ui/pagination";

describe("pagination", () => {
  it("uses API pagination metadata", async () => {
    const onNext = vi.fn();
    const user = userEvent.setup();
    render(
      <PaginationBar
        pagination={{ limit: 50, offset: 0, total: 80, returned: 50 }}
        onPrevious={() => undefined}
        onNext={onNext}
      />,
    );
    expect(screen.getByText("Showing 1–50 of 80")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Next" }));
    expect(onNext).toHaveBeenCalled();
  });
});
