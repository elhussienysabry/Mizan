import { X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { Button } from "@/components/ui/button";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { filterChipVariants, motionTiming, transitionFor } from "@/lib/motion";

export function FilterChips({
  items,
  onClearAll,
}: {
  items: Array<{ id: string; label: string; onClear: () => void }>;
  onClearAll?: () => void;
}) {
  const reduced = usePrefersReducedMotion();
  if (items.length === 0) {
    return null;
  }
  return (
    <div className="flex flex-wrap items-center gap-2" aria-label="Active filters">
      <AnimatePresence>
        {items.map((item) => (
          <motion.button
            key={item.id}
            type="button"
            className="inline-flex items-center gap-1 rounded-[2px] border border-accent/40 bg-accent/10 px-2 py-1 text-xs text-ink"
            variants={filterChipVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            transition={transitionFor(reduced, motionTiming.short)}
            onClick={item.onClear}
          >
            {item.label}
            <X className="h-3 w-3" aria-hidden="true" />
            <span className="sr-only">Clear {item.label}</span>
          </motion.button>
        ))}
      </AnimatePresence>
      {onClearAll ? (
        <Button variant="ghost" size="compact" onClick={onClearAll}>
          Clear filters
        </Button>
      ) : null}
    </div>
  );
}
