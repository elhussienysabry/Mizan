import { motion } from "motion/react";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { transitionFor } from "@/lib/motion";
import { cn } from "@/lib/utils";

export function WorkflowStepper({
  steps,
  current,
}: {
  steps: string[];
  current: number;
}) {
  const reduced = usePrefersReducedMotion();
  return (
    <ol className="grid gap-2 md:grid-cols-3 xl:grid-cols-6">
      {steps.map((step, index) => {
        const state = index < current ? "done" : index === current ? "current" : "todo";
        return (
          <motion.li
            key={step}
            className={cn(
              "rounded-[2px] border px-3 py-2 text-sm",
              state === "current"
                ? "border-accent bg-accent/15 text-ink"
                : state === "done"
                  ? "border-success/40 bg-success/10 text-ink"
                  : "border-line text-ink-soft",
            )}
            initial={reduced ? false : { opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={transitionFor(reduced, 0.2)}
          >
            <p className="text-[11px] uppercase tracking-[0.14em] text-muted">Step {index + 1}</p>
            <p>{step}</p>
          </motion.li>
        );
      })}
    </ol>
  );
}
