import { formatDecimalAmount } from "@/lib/money";

export function AmountText({
  value,
  currency,
  availability,
}: {
  value: string | null | undefined;
  currency?: string | null;
  availability?: string | null;
}) {
  return (
    <span className="block text-right font-mono text-xs tabular-nums">
      {formatDecimalAmount(value, currency, availability)}
    </span>
  );
}
