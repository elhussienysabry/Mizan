import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ToastProvider } from "@/components/ui/toast";
import { useToast } from "@/components/ui/toast-context";

function Probe() {
  const { push } = useToast();
  return (
    <>
      <button type="button" onClick={() => push("Saved.")}>
        Succeed
      </button>
      <button type="button" onClick={() => push("Amount could not be loaded.", "danger")}>
        Fail
      </button>
    </>
  );
}

describe("toast notifications", () => {
  it("keeps financial errors visible until they are dismissed", async () => {
    const user = userEvent.setup();
    render(
      <ToastProvider>
        <Probe />
      </ToastProvider>,
    );
    await user.click(screen.getByRole("button", { name: "Fail" }));
    expect(screen.getByText("Amount could not be loaded.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Dismiss error" }));
    await waitFor(() => {
      expect(screen.queryByText("Amount could not be loaded.")).not.toBeInTheDocument();
    });
  });
});
