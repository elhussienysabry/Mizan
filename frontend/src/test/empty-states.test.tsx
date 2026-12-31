import { render, screen } from "@testing-library/react";
import { EmptyState } from "@/components/ui/states";

describe("empty states", () => {
  it("renders an explicit empty message", () => {
    render(<EmptyState title="No exceptions match this query" />);
    expect(screen.getByText("No exceptions match this query")).toBeInTheDocument();
  });
});
