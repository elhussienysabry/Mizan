const DECIMAL_PATTERN = /^-?\d+(\.\d+)?$/;

export function isDecimalText(value: string): boolean {
  return DECIMAL_PATTERN.test(value);
}

export function formatDecimalAmount(
  value: string | null | undefined,
  currency: string | null | undefined,
  availability?: string | null,
): string {
  if (availability && availability !== "available") {
    return availability;
  }
  if (value == null || value === "") {
    return "unavailable";
  }
  if (!isDecimalText(value)) {
    return value;
  }
  const unit = currency && currency.trim() ? currency : "EGP";
  return `${value} ${unit}`;
}
