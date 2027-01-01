import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Button, IconButton } from "@/components/ui/button";

describe("button system", () => {
  it("renders primary, secondary, outline, ghost, destructive, compact, and loading states", async () => {
    const user = userEvent.setup();
    const onClick = vi.fn();
    render(
      <>
        <Button onClick={onClick}>Create run</Button>
        <Button variant="secondary">Cancel</Button>
        <Button variant="outline">Refresh</Button>
        <Button variant="ghost">Clear selection</Button>
        <Button variant="destructive">Delete draft</Button>
        <Button size="compact">Copy</Button>
        <Button loading>Working</Button>
        <IconButton label="Collapse sidebar">
          <span>›</span>
        </IconButton>
      </>,
    );
    await user.click(screen.getByRole("button", { name: "Create run" }));
    expect(onClick).toHaveBeenCalledTimes(1);
    expect(screen.getByRole("button", { name: "Cancel" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Refresh" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Clear selection" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Delete draft" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Copy" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Working" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Working" })).toHaveAttribute("aria-busy", "true");
    expect(screen.getByRole("button", { name: "Collapse sidebar" })).toBeInTheDocument();
  });
});
