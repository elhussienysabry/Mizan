import { formatDecimalAmount, isDecimalText } from "@/lib/money";

describe("financial decimal display", () => {
  it("keeps decimal text and currency without converting to Number", () => {
    expect(isDecimalText("12.50")).toBe(true);
    expect(formatDecimalAmount("12.50", "EGP", "available")).toBe("12.50 EGP");
    expect(formatDecimalAmount("0.00", "EGP", "available")).toBe("0.00 EGP");
  });

  it("distinguishes unavailable values from zero", () => {
    expect(formatDecimalAmount(null, "EGP", "missing")).toBe("missing");
    expect(formatDecimalAmount(null, "EGP", "unavailable")).toBe("unavailable");
    expect(formatDecimalAmount(null, "EGP")).toBe("unavailable");
  });
});
