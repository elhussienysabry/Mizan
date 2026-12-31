import type { ReactNode } from "react";

export function TechnicalDetailsDisclosure({
  title = "Technical details",
  children,
}: {
  title?: string;
  children: ReactNode;
}) {
  return (
    <details className="rounded-[2px] border border-dashed border-line bg-surface px-3 py-2">
      <summary className="cursor-pointer text-sm text-ink-soft">{title}</summary>
      <div className="mt-2 grid gap-2 font-mono text-xs text-ink-soft">{children}</div>
    </details>
  );
}
