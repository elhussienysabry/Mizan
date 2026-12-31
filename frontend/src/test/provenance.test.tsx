import { render, screen } from "@testing-library/react";
import { ProvenanceBadge } from "@/components/finance/ProvenanceBadge";

describe("provenance display", () => {
  it("keeps caller_declared distinct from engine_evaluated", () => {
    const { rerender } = render(<ProvenanceBadge value="engine_evaluated" />);
    expect(screen.getByText("Engine-evaluated (engine_evaluated)")).toBeInTheDocument();
    rerender(<ProvenanceBadge value="caller_declared" />);
    expect(screen.getByText("Caller-declared (caller_declared)")).toBeInTheDocument();
  });
});
