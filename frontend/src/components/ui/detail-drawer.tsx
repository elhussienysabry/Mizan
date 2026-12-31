import { useRef, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Button } from "@/components/ui/button";
import { useFocusTrap } from "@/hooks/useFocusTrap";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { drawerVariants, motionTiming, overlayVariants, transitionFor } from "@/lib/motion";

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
  const panelRef = useRef<HTMLElement | null>(null);
  useFocusTrap(open, panelRef, onClose);

  return (
    <AnimatePresence>
      {open ? (
        <motion.div
          className="fixed inset-0 z-40 flex justify-end bg-board-deep/60"
          variants={overlayVariants}
          initial="initial"
          animate="animate"
          exit="exit"
          transition={transitionFor(reduced, motionTiming.short)}
        >
          <button type="button" className="flex-1" aria-label="Close details" onClick={onClose} />
          <motion.aside
            ref={panelRef}
            role="dialog"
            aria-modal="true"
            aria-labelledby="detail-drawer-title"
            className="surface-card h-full w-full max-w-lg overflow-y-auto border-l border-line bg-surface p-5 shadow-[var(--shadow-lift)]"
            variants={drawerVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            transition={transitionFor(reduced, motionTiming.normal)}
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
        </motion.div>
      ) : null}
    </AnimatePresence>
  );
}
