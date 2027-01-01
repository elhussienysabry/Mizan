import { act, renderHook } from "@testing-library/react";
import { usePage } from "@/hooks/usePage";

describe("pagination offsets", () => {
  it("does not advance past the last API page", () => {
    const { result } = renderHook(() => usePage(50));
    act(() => result.current.next(8));
    expect(result.current.offset).toBe(0);
    act(() => result.current.next(80));
    expect(result.current.offset).toBe(50);
  });
});
