import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router-dom";
import { AppShell } from "@/app/AppShell";
import { renderWithProviders } from "@/test/render";

function mockMatchMedia(desktop: boolean) {
  window.matchMedia = (query: string) =>
    ({
      matches: desktop ? query.includes("min-width: 768px") : false,
      media: query,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      addListener: vi.fn(),
      removeListener: vi.fn(),
      dispatchEvent: vi.fn(),
      onchange: null,
    }) as MediaQueryList;
}

function renderShell() {
  return renderWithProviders(
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<p>Dashboard body</p>} />
      </Route>
    </Routes>,
  );
}

describe("responsive navigation", () => {
  afterEach(() => {
    mockMatchMedia(false);
    sessionStorage.clear();
  });

  it("exposes primary destinations and a mobile menu control", async () => {
    mockMatchMedia(false);
    const user = userEvent.setup();
    renderShell();
    expect(screen.getByRole("navigation", { name: "Primary" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Overview" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Analytics" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Ingestion" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Matching runs" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Open navigation" }));
    expect(screen.getByRole("button", { name: "Close navigation" })).toBeInTheDocument();
  });

  it("collapses the desktop sidebar and shows an item tooltip", async () => {
    mockMatchMedia(true);
    const user = userEvent.setup();
    renderShell();
    expect(screen.getByRole("button", { name: "Collapse sidebar" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Collapse sidebar" }));
    expect(screen.getByRole("button", { name: "Expand sidebar" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Overview" })).toBeInTheDocument();
    await user.hover(screen.getByRole("link", { name: "Ingestion" }));
    expect(await screen.findByRole("tooltip")).toHaveTextContent("Ingestion");
  });
});
