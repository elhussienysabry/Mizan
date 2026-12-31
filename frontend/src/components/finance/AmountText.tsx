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
  return <span className="font-mono text-xs">{formatDecimalAmount(value, currency, availability)}</span>;
}
