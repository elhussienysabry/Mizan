import { AnimatePresence, motion } from "motion/react";
import type { ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { useInsideStagger } from "@/components/ui/stagger-context";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { cardVariants, loadingVariants, motionTiming, transitionFor } from "@/lib/motion";
import { cn } from "@/lib/utils";

export function LoadingState({ label = "Loading" }: { label?: string }) {
  const reduced = usePrefersReducedMotion();
  return (
    <motion.div
      role="status"
      className="surface-card rounded-[2px] border border-line bg-surface px-4 py-6"
      variants={loadingVariants}
      initial={reduced ? false : "initial"}
      animate="animate"
      exit="exit"
      transition={transitionFor(reduced, motionTiming.control)}
    >
      <Skeleton className="mb-3 h-2 w-28" />
      <Skeleton className="mb-2 h-2 w-full max-w-md" />
      <Skeleton className="h-2 w-2/3 max-w-sm" />
      <p className="mt-3 text-sm text-ink-soft">{label}…</p>
    </motion.div>
  );
}

export function EmptyState({ title, detail }: { title: string; detail?: string }) {
  const reduced = usePrefersReducedMotion();
  const staggered = useInsideStagger();
  return (
    <motion.div
      className="rounded-[2px] border border-dashed border-line bg-surface/80 px-4 py-8 text-center"
      variants={cardVariants}
      initial={staggered || reduced ? false : "initial"}
      animate="animate"
      transition={transitionFor(reduced, motionTiming.collapse)}
    >
      <div className="mx-auto mb-3 h-8 w-8 rounded-full border border-line bg-elevated" aria-hidden="true" />
      <p className="font-medium text-ink">{title}</p>
      {detail ? <p className="mt-1 text-sm text-ink-soft">{detail}</p> : null}
    </motion.div>
  );
}

export function ErrorState({
  title = "Unable to load this view",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div role="alert" className="rounded-[2px] border border-danger/40 bg-danger/10 px-4 py-4">
      <p className="font-medium text-danger">{title}</p>
      <p className="mt-1 text-sm text-ink">{message}</p>
      {onRetry ? (
        <Button className="mt-3" variant="secondary" onClick={onRetry}>
          Retry
        </Button>
      ) : null}
    </div>
  );
}

export function SuccessBanner({ children }: { children: ReactNode }) {
  const reduced = usePrefersReducedMotion();
  return (
    <motion.p
      role="status"
      className="rounded-[2px] border border-success/40 bg-success/10 px-3 py-2 text-sm text-success"
      initial={reduced ? false : { opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={transitionFor(reduced, motionTiming.control)}
    >
      {children}
    </motion.p>
  );
}

export function Notice({ children }: { children: ReactNode }) {
  return (
    <div className="min-w-0 break-words rounded-[2px] border border-warning/35 bg-warning/10 px-3 py-2 text-sm text-ink">
      {children}
    </div>
  );
}

export function Skeleton({ className = "h-16" }: { className?: string }) {
  return <div className={cn("skeleton-shimmer rounded-[2px]", className)} />;
}

export function Presence({ show, children }: { show: boolean; children: ReactNode }) {
  return <AnimatePresence mode="wait">{show ? children : null}</AnimatePresence>;
}
