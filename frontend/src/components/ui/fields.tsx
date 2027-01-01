import { motion } from "motion/react";
import type { ReactNode } from "react";
import { Label } from "@/components/ui/label";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { transitionFor } from "@/lib/motion";

export function Field({
  label,
  htmlFor,
  error,
  children,
}: {
  label: string;
  htmlFor: string;
  error?: string;
  children: ReactNode;
}) {
  const reduced = usePrefersReducedMotion();
  return (
    <div className="grid gap-1">
      <Label htmlFor={htmlFor}>{label}</Label>
      {children}
      {error ? (
        <motion.p
          role="alert"
          className="text-xs text-danger"
          initial={reduced ? false : { opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          transition={transitionFor(reduced, 0.16)}
        >
          {error}
        </motion.p>
      ) : null}
    </div>
  );
}

export function KeyValue({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div className="grid gap-0.5">
      <dt className="text-xs uppercase tracking-wide text-muted">{label}</dt>
      <dd className="break-all text-sm">{value ?? "—"}</dd>
    </div>
  );
}
