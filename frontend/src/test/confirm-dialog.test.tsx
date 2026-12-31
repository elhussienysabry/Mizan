import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";

describe("confirm dialog", () => {
  it("closes on Escape and keeps confirmation actions available", async () => {
    const user = userEvent.setup();
    const onCancel = vi.fn();
    const onConfirm = vi.fn();
    render(
      <ConfirmDialog
        open
        title="Confirm ingestion"
        description="The API will read the selected directory."
        confirmLabel="Start ingestion"
        onCancel={onCancel}
        onConfirm={onConfirm}
      />,
    );
    expect(screen.getByRole("dialog", { name: "Confirm ingestion" })).toBeInTheDocument();
    await user.keyboard("{Escape}");
    expect(onCancel).toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: "Start ingestion" }));
    expect(onConfirm).toHaveBeenCalled();
  });
});
