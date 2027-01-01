import { Check, Copy } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useToast } from "@/components/ui/toast-context";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { iconSwapVariants, motionTiming, transitionFor } from "@/lib/motion";

export function CopyButton({
  value,
  label = "Copy",
}: {
  value: string;
  label?: string;
}) {
  const { push } = useToast();
  const reduced = usePrefersReducedMotion();
  const [copied, setCopied] = useState(false);

  return (
    <Button
      variant="ghost"
      size="compact"
      onClick={() => {
        void navigator.clipboard
          .writeText(value)
          .then(() => {
            setCopied(true);
            push("Copied to clipboard.");
            window.setTimeout(() => setCopied(false), 1600);
          })
          .catch(() => {
            push("Unable to copy this value.", "danger");
          });
      }}
    >
      <span className="inline-flex items-center gap-1.5">
        <AnimatePresence mode="wait" initial={false}>
          <motion.span
            key={copied ? "copied" : "copy"}
            className="inline-flex"
            variants={iconSwapVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            transition={transitionFor(reduced, motionTiming.short)}
          >
            {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
          </motion.span>
        </AnimatePresence>
        {copied ? "Copied" : label}
      </span>
    </Button>
  );
}
