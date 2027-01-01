import type { ReactNode } from "react";

export function MetricTile({
  label,
  value,
  hint,
}: {
  label: string;
  value: ReactNode;
  hint?: string;
}) {
  return (
    <div className="rounded-[2px] bg-paper px-4 py-3 text-paper-ink shadow-[var(--shadow-soft)]">
      <p className="text-[11px] uppercase tracking-[0.14em] text-paper-ink/70">{label}</p>
      <p className="mt-1 font-display text-2xl font-semibold tracking-tight">{value}</p>
      {hint ? <p className="mt-1 text-xs text-paper-ink/70">{hint}</p> : null}
    </div>
  );
}
