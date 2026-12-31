import type { ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Button } from "@/components/ui/button";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { drawerVariants, transitionFor } from "@/lib/motion";

export function DetailDrawer({
  open,
  title,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  const reduced = usePrefersReducedMotion();
  return (
    <AnimatePresence>
      {open ? (
        <div className="fixed inset-0 z-40 flex justify-end bg-board-deep/60">
          <button type="button" className="flex-1" aria-label="Close details" onClick={onClose} />
          <motion.aside
            role="dialog"
            aria-modal="true"
            aria-labelledby="detail-drawer-title"
            className="h-full w-full max-w-lg overflow-y-auto border-l border-line bg-surface p-5"
            variants={drawerVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            transition={transitionFor(reduced, 0.28)}
          >
            <div className="mb-4 flex items-start justify-between gap-3">
              <h2 id="detail-drawer-title" className="font-display text-xl font-semibold">
                {title}
              </h2>
              <Button variant="secondary" size="sm" onClick={onClose}>
                Close
              </Button>
            </div>
            {children}
          </motion.aside>
        </div>
      ) : null}
    </AnimatePresence>
  );
}
