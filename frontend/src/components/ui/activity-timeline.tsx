import { motion } from "motion/react";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { transitionFor } from "@/lib/motion";

export function ActivityTimeline({
  items,
}: {
  items: Array<{ id: string; title: string; detail?: string; meta?: string }>;
}) {
  const reduced = usePrefersReducedMotion();
  return (
    <ol className="grid gap-3 border-l border-line pl-4">
      {items.map((item, index) => (
        <motion.li
          key={item.id}
          initial={reduced ? false : { opacity: 0, x: -6 }}
          animate={{ opacity: 1, x: 0 }}
          transition={transitionFor(reduced, 0.18 + index * 0.03)}
        >
          <p className="text-xs uppercase tracking-wide text-muted">{item.title}</p>
          {item.detail ? <p className="text-sm">{item.detail}</p> : null}
          {item.meta ? <p className="text-xs text-ink-soft">{item.meta}</p> : null}
        </motion.li>
      ))}
    </ol>
  );
}

export function StatusTimeline({
  steps,
}: {
  steps: Array<{ label: string; value: string; done?: boolean }>;
}) {
  return (
    <ol className="grid gap-2">
      {steps.map((step) => (
        <li key={step.label} className="flex items-center justify-between gap-3 text-sm">
          <span className="text-ink-soft">{step.label}</span>
          <span className={step.done ? "text-success" : "text-ink"}>{step.value}</span>
        </li>
      ))}
    </ol>
  );
}
