import { useRef } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Button } from "@/components/ui/button";
import { useFocusTrap } from "@/hooks/useFocusTrap";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { dialogVariants, motionTiming, overlayVariants, transitionFor } from "@/lib/motion";

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel,
  pending,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel: string;
  pending?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  const reduced = usePrefersReducedMotion();
  const panelRef = useRef<HTMLDivElement | null>(null);
  useFocusTrap(open, panelRef, pending ? undefined : onCancel);

  return (
    <AnimatePresence>
      {open ? (
        <motion.div
          className="fixed inset-0 z-50 flex items-center justify-center bg-board-deep/70 p-4 backdrop-blur-[2px]"
          variants={overlayVariants}
          initial="initial"
          animate="animate"
          exit="exit"
          transition={transitionFor(reduced, motionTiming.short)}
          onClick={() => {
            if (!pending) {
              onCancel();
            }
          }}
        >
          <motion.div
            ref={panelRef}
            role="dialog"
            aria-modal="true"
            aria-labelledby="confirm-title"
            className="surface-card w-full max-w-md rounded-[2px] border border-line bg-surface p-5 shadow-[var(--shadow-lift)]"
            variants={dialogVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            transition={transitionFor(reduced, motionTiming.control)}
            onClick={(event) => event.stopPropagation()}
          >
            <h2 id="confirm-title" className="font-display text-lg font-semibold">
              {title}
            </h2>
            <p className="mt-2 text-sm text-ink-soft">{description}</p>
            <div className="mt-4 flex justify-end gap-2">
              <Button variant="secondary" onClick={onCancel} disabled={pending}>
                Cancel
              </Button>
              <Button onClick={onConfirm} loading={pending}>
                {pending ? "Working…" : confirmLabel}
              </Button>
            </div>
          </motion.div>
        </motion.div>
      ) : null}
    </AnimatePresence>
  );
}
