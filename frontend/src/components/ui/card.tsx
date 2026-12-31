import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export function Card({
  title,
  kicker,
  children,
  className,
  actions,
  tone = "board",
}: {
  title?: string;
  kicker?: string;
  children: ReactNode;
  className?: string;
  actions?: ReactNode;
  tone?: "board" | "paper";
}) {
  const paper = tone === "paper";
  return (
    <section
      className={cn(
        "min-w-0 rounded-[2px] border p-4 shadow-[var(--shadow-soft)]",
        paper
          ? "border-transparent bg-paper text-paper-ink"
          : "border-dashed border-line bg-[rgb(244_240_228_/_0.043)] text-ink",
        className,
      )}
    >
      {(title || actions || kicker) && (
        <div className="mb-3 flex items-start justify-between gap-3">
          <div>
            {kicker ? (
              <p className={cn("font-script text-lg leading-none", paper ? "text-paper-ink/70" : "text-accent")}>
                {kicker}
              </p>
            ) : null}
            {title ? (
              <h2 className={cn("font-display text-lg font-semibold tracking-tight", kicker ? "mt-1" : "")}>
                {title}
              </h2>
            ) : null}
          </div>
          {actions}
        </div>
      )}
      {children}
    </section>
  );
}
