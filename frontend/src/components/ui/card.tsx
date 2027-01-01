import { motion } from "motion/react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { useInsideStagger } from "@/components/ui/stagger-context";
import { cardVariants, motionTiming, transitionFor } from "@/lib/motion";
import { cn } from "@/lib/utils";

export function Card({
  title,
  kicker,
  children,
  className,
  actions,
  tone = "board",
  interactive = false,
}: {
  title?: string;
  kicker?: string;
  children: ReactNode;
  className?: string;
  actions?: ReactNode;
  tone?: "board" | "paper";
  interactive?: boolean;
}) {
  const paper = tone === "paper";
  const reduced = usePrefersReducedMotion();
  const staggered = useInsideStagger();
  return (
    <motion.section
      className={cn(
        "min-w-0 rounded-[2px] border p-4 shadow-[var(--shadow-soft)]",
        paper
          ? "paper-card border-transparent text-paper-ink"
          : "surface-card border-line/80 text-ink",
        interactive
          ? "cursor-pointer transition-[transform,border-color,background-color,box-shadow] duration-200 hover:-translate-y-0.5 hover:border-accent/45 hover:shadow-[var(--shadow-lift)] focus-within:border-accent/50"
          : "",
        className,
      )}
      variants={cardVariants}
      initial={staggered || reduced ? false : "initial"}
      animate="animate"
      transition={transitionFor(reduced, motionTiming.collapse)}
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
    </motion.section>
  );
}

export function InteractiveCard({
  to,
  title,
  detail,
  icon,
}: {
  to: string;
  title: string;
  detail: string;
  icon?: ReactNode;
}) {
  const reduced = usePrefersReducedMotion();
  return (
    <motion.div
      whileHover={reduced ? undefined : { y: -3 }}
      whileTap={reduced ? undefined : { scale: 0.99 }}
      transition={transitionFor(reduced, motionTiming.short)}
    >
      <Link
        to={to}
        className="group flex min-w-0 items-start gap-3 rounded-[2px] border border-line bg-[rgb(244_240_228_/_0.04)] p-4 text-ink shadow-[var(--shadow-soft)] transition-[border-color,background-color,box-shadow] duration-200 hover:border-accent/50 hover:bg-[rgb(244_240_228_/_0.08)] hover:shadow-[var(--shadow-lift)] focus-visible:border-accent"
      >
        {icon ? (
          <span className="mt-0.5 text-accent transition-transform duration-200 group-hover:translate-x-0.5 group-hover:scale-110 group-focus-visible:scale-110">
            {icon}
          </span>
        ) : null}
        <span className="min-w-0 flex-1">
          <span className="flex items-center justify-between gap-2">
            <span className="block font-medium">{title}</span>
            <span className="text-xs text-muted transition-transform duration-200 group-hover:translate-x-0.5 group-hover:text-accent">
              →
            </span>
          </span>
          <span className="mt-1 block text-sm text-ink-soft">{detail}</span>
        </span>
      </Link>
    </motion.div>
  );
}
