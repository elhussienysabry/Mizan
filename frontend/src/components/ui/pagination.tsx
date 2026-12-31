import { motion } from "motion/react";
import { Button } from "@/components/ui/button";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import type { PaginationMeta } from "@/lib/api/types";
import { motionTiming, transitionFor } from "@/lib/motion";

export function PaginationBar({
  pagination,
  onPrevious,
  onNext,
}: {
  pagination: PaginationMeta;
  onPrevious: () => void;
  onNext: () => void;
}) {
  const reduced = usePrefersReducedMotion();
  const start = pagination.total === 0 ? 0 : pagination.offset + 1;
  const end = pagination.offset + pagination.returned;
  return (
    <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-sm text-muted">
      <motion.p
        key={`${pagination.offset}-${pagination.returned}-${pagination.total}`}
        initial={reduced ? false : { opacity: 0, y: 4 }}
        animate={{ opacity: 1, y: 0 }}
        transition={transitionFor(reduced, motionTiming.short)}
      >
        Showing {start}–{end} of {pagination.total}
      </motion.p>
      <div className="flex gap-2">
        <Button variant="secondary" size="sm" onClick={onPrevious} disabled={pagination.offset === 0}>
          Previous
        </Button>
        <Button
          variant="secondary"
          size="sm"
          onClick={onNext}
          disabled={pagination.offset + pagination.returned >= pagination.total}
        >
          Next
        </Button>
      </div>
    </div>
  );
}
