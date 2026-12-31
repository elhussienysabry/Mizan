import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export function Card({
  title,
  children,
  className,
  actions,
}: {
  title?: string;
  children: ReactNode;
  className?: string;
  actions?: ReactNode;
}) {
  return (
    <section className={cn("rounded-lg border border-line bg-panel p-4 shadow-sm", className)}>
      {(title || actions) && (
        <div className="mb-3 flex items-start justify-between gap-3">
          {title ? <h2 className="text-base font-semibold">{title}</h2> : <span />}
          {actions}
        </div>
      )}
      {children}
    </section>
  );
}
