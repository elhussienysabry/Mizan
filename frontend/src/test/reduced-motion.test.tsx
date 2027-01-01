import { render, screen } from "@testing-library/react";
import { ContextualEmptyState } from "@/components/ui/contextual-empty-state";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";

function Probe() {
  const reduced = usePrefersReducedMotion();
  return <p>{reduced ? "reduced" : "full"}</p>;
}

describe("reduced motion", () => {
  it("reports the media query and still renders empty-state content", () => {
    window.matchMedia = ((query: string) => ({
      matches: query.includes("prefers-reduced-motion"),
      media: query,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      addListener: vi.fn(),
      removeListener: vi.fn(),
      dispatchEvent: vi.fn(),
      onchange: null,
    })) as typeof window.matchMedia;
    render(
      <>
        <Probe />
        <ContextualEmptyState title="No exceptions match this query" />
      </>,
    );
    expect(screen.getByText("reduced")).toBeInTheDocument();
    expect(screen.getByText("No exceptions match this query")).toBeInTheDocument();
  });
});
