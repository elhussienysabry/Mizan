import { CheckCircle2, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useCallback, useMemo, useState, type ReactNode } from "react";
import { IconButton } from "@/components/ui/button";
import { ToastContext, type ToastTone } from "@/components/ui/toast-context";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { motionTiming, toastVariants, transitionFor } from "@/lib/motion";

type ToastItem = { id: number; message: string; tone: ToastTone };

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const dismiss = useCallback((id: number) => {
    setItems((current) => current.filter((item) => item.id !== id));
  }, []);
  const push = useCallback(
    (message: string, tone: ToastTone = "ok") => {
      const id = Date.now() + Math.floor(Math.random() * 1000);
      setItems((current) => [...current, { id, message, tone }]);
      if (tone !== "danger") {
        window.setTimeout(() => dismiss(id), 3200);
      }
    },
    [dismiss],
  );
  const value = useMemo(() => ({ push }), [push]);
  const reduced = usePrefersReducedMotion();
  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="pointer-events-none fixed right-4 bottom-4 z-50 grid gap-2" aria-live="polite">
        <AnimatePresence>
          {items.map((item) => (
            <motion.div
              key={item.id}
              layout={!reduced}
              variants={toastVariants}
              initial="initial"
              animate="animate"
              exit="exit"
              transition={transitionFor(reduced, motionTiming.control)}
              className={
                item.tone === "danger"
                  ? "pointer-events-auto flex items-start gap-2 rounded-[2px] border border-danger/40 bg-surface px-3 py-2 text-sm text-danger shadow-[var(--shadow-lift)]"
                  : "pointer-events-auto flex items-start gap-2 rounded-[2px] border border-success/40 bg-surface px-3 py-2 text-sm text-success shadow-[var(--shadow-lift)]"
              }
            >
              {item.tone === "ok" ? <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" /> : null}
              <p className="min-w-0 flex-1">{item.message}</p>
              {item.tone === "danger" ? (
                <IconButton
                  label="Dismiss error"
                  variant="ghost"
                  className="h-6 w-6 text-danger"
                  onClick={() => dismiss(item.id)}
                >
                  <X className="h-3.5 w-3.5" />
                </IconButton>
              ) : null}
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </ToastContext.Provider>
  );
}
