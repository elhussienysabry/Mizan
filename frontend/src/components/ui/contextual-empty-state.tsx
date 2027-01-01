import { motion } from "motion/react";
import type { ReactNode } from "react";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { transitionFor } from "@/lib/motion";

export function ContextualEmptyState({
  title,
  detail,
  action,
}: {
  title: string;
  detail?: string;
  action?: ReactNode;
}) {
  const reduced = usePrefersReducedMotion();
  return (
    <motion.div
      className="rounded-[2px] border border-dashed border-line bg-surface/80 px-4 py-8 text-center"
      initial={reduced ? false : { opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={transitionFor(reduced, 0.24)}
    >
      <p className="font-medium text-ink">{title}</p>
      {detail ? <p className="mt-1 text-sm text-ink-soft">{detail}</p> : null}
      {action ? <div className="mt-4">{action}</div> : null}
    </motion.div>
  );
}
