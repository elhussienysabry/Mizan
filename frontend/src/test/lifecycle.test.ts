import { isMatchingRunFinalized, isMatchingRunOpen } from "@/lib/lifecycle";

describe("matching run lifecycle controls", () => {
  it("allows execute and finalize only for open RUNNING runs", () => {
    expect(isMatchingRunOpen("RUNNING", null)).toBe(true);
    expect(isMatchingRunOpen("COMPLETED", "2026-12-31T00:00:00+00:00")).toBe(false);
    expect(isMatchingRunFinalized("COMPLETED", "2026-12-31T00:00:00+00:00")).toBe(true);
    expect(isMatchingRunFinalized("RUNNING", null)).toBe(false);
  });
});
