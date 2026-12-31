import { ChevronDown } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useState, type ReactNode } from "react";
import { CopyButton } from "@/components/ui/copy-button";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { expandVariants, motionTiming, transitionFor } from "@/lib/motion";

export function TechnicalDetailsDisclosure({
  title = "Technical details",
  children,
  copyValue,
}: {
  title?: string;
  children: ReactNode;
  copyValue?: string;
}) {
  const reduced = usePrefersReducedMotion();
  const [open, setOpen] = useState(false);
  return (
    <div className="rounded-[2px] border border-dashed border-line bg-surface px-3 py-2">
      <button
        type="button"
        className="flex w-full cursor-pointer items-center gap-2 text-left text-sm text-ink-soft transition-colors duration-150 hover:text-ink"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
      >
        <motion.span animate={{ rotate: open ? 0 : -90 }} transition={transitionFor(reduced, motionTiming.short)}>
          <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
        </motion.span>
        {title}
      </button>
      <AnimatePresence initial={false}>
        {open ? (
          <motion.div
            className="overflow-hidden"
            variants={expandVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            transition={transitionFor(reduced, motionTiming.collapse)}
          >
            <div className="mt-2 grid gap-2 font-mono text-xs text-ink-soft">{children}</div>
            {copyValue ? (
              <div className="mt-2">
                <CopyButton value={copyValue} label="Copy identifiers" />
              </div>
            ) : null}
          </motion.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
}
