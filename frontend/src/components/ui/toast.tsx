import { AnimatePresence, motion } from "motion/react";
import { useCallback, useMemo, useState, type ReactNode } from "react";
import { ToastContext, type ToastTone } from "@/components/ui/toast-context";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { toastVariants, transitionFor } from "@/lib/motion";

type ToastItem = { id: number; message: string; tone: ToastTone };

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const push = useCallback((message: string, tone: ToastTone = "ok") => {
    const id = Date.now();
    setItems((current) => [...current, { id, message, tone }]);
    window.setTimeout(() => {
      setItems((current) => current.filter((item) => item.id !== id));
    }, 3200);
  }, []);
  const value = useMemo(() => ({ push }), [push]);
  const reduced = usePrefersReducedMotion();
  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="pointer-events-none fixed right-4 bottom-4 z-50 grid gap-2" aria-live="polite">
        <AnimatePresence>
          {items.map((item) => (
            <motion.p
              key={item.id}
              variants={toastVariants}
              initial="initial"
              animate="animate"
              exit="exit"
              transition={transitionFor(reduced, 0.18)}
              className={
                item.tone === "danger"
                  ? "pointer-events-auto rounded-[2px] border border-danger/40 bg-surface px-3 py-2 text-sm text-danger shadow-[var(--shadow-lift)]"
                  : "pointer-events-auto rounded-[2px] border border-success/40 bg-surface px-3 py-2 text-sm text-success shadow-[var(--shadow-lift)]"
              }
            >
              {item.message}
            </motion.p>
          ))}
        </AnimatePresence>
      </div>
    </ToastContext.Provider>
  );
}
