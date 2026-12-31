import { useEffect, useRef, useState, type ReactNode } from "react";
import { motion } from "motion/react";
import { useInsideStagger } from "@/components/ui/stagger-context";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { cardVariants, easeOutCubic, motionTiming, transitionFor } from "@/lib/motion";

function parseCount(value: string): number | null {
  return /^\d+$/.test(value) ? Number(value) : null;
}

export function AnimatedMetricCard({
  label,
  value,
  hint,
  explanation,
}: {
  label: string;
  value: ReactNode;
  hint?: string;
  explanation?: string;
}) {
  const reduced = usePrefersReducedMotion();
  const staggered = useInsideStagger();
  const text = typeof value === "string" || typeof value === "number" ? String(value) : null;
  const target = text ? parseCount(text) : null;
  const [shown, setShown] = useState(target ?? 0);
  const shownRef = useRef(shown);

  useEffect(() => {
    shownRef.current = shown;
  }, [shown]);

  useEffect(() => {
    if (target === null || reduced) {
      return;
    }
    const start = shownRef.current;
    const delta = target - start;
    if (delta === 0) {
      return;
    }
    const started = performance.now();
    let frame = 0;
    const duration = motionTiming.count * 1000;
    const tick = (now: number) => {
      const progress = Math.min((now - started) / duration, 1);
      setShown(Math.round(start + delta * easeOutCubic(progress)));
      if (progress < 1) {
        frame = requestAnimationFrame(tick);
      }
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [reduced, target]);

  const display = reduced || target === null ? value : String(shown);

  return (
    <motion.div
      className="paper-card rounded-[2px] px-4 py-3 text-paper-ink shadow-[var(--shadow-soft)]"
      variants={cardVariants}
      initial={staggered || reduced ? false : "initial"}
      animate="animate"
      transition={transitionFor(reduced, motionTiming.collapse)}
    >
      <p className="text-[11px] uppercase tracking-[0.14em] text-paper-ink/70">{label}</p>
      <p className="mt-1 font-display text-2xl font-semibold tracking-tight">{display}</p>
      {hint ? <p className="mt-1 text-xs text-paper-ink/70">{hint}</p> : null}
      {explanation ? <p className="mt-1 text-xs text-paper-ink/70">{explanation}</p> : null}
    </motion.div>
  );
}
