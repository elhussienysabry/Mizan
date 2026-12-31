import { cva, type VariantProps } from "class-variance-authority";
import { LoaderCircle } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { iconSwapVariants, motionTiming, transitionFor } from "@/lib/motion";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "relative inline-flex items-center justify-center gap-2 overflow-hidden rounded-[3px] text-sm font-medium shadow-[var(--shadow-button)] transition-[background-color,color,border-color,box-shadow,filter] duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-board focus-visible:shadow-[var(--shadow-focus)] disabled:pointer-events-none disabled:opacity-45 disabled:shadow-none",
  {
    variants: {
      variant: {
        primary:
          "btn-primary-sheen bg-accent text-note-ink shadow-[var(--shadow-button-primary)] hover:bg-accent-hover hover:shadow-[var(--shadow-button-primary)]",
        secondary:
          "border border-line bg-elevated text-ink hover:border-line-strong hover:bg-surface hover:shadow-[var(--shadow-lift)]",
        outline:
          "border border-accent/50 bg-transparent text-accent hover:border-accent hover:bg-accent/10",
        ghost: "bg-transparent text-ink-soft shadow-none hover:bg-elevated hover:text-ink",
        danger:
          "bg-danger text-note-ink hover:bg-pink hover:shadow-[var(--shadow-lift)]",
        destructive:
          "bg-danger text-note-ink hover:bg-pink hover:shadow-[var(--shadow-lift)]",
      },
      size: {
        md: "h-9 px-3.5",
        sm: "h-8 px-2.5 text-xs",
        compact: "h-7 px-2 text-xs",
        icon: "h-9 w-9 px-0",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "md",
    },
  },
);

type NativeButtonProps = Omit<
  ButtonHTMLAttributes<HTMLButtonElement>,
  "onAnimationStart" | "onDrag" | "onDragStart" | "onDragEnd"
>;

type ButtonProps = NativeButtonProps &
  VariantProps<typeof buttonVariants> & {
    loading?: boolean;
    icon?: ReactNode;
    glow?: boolean;
  };

export function Button({
  className,
  variant,
  size,
  type = "button",
  loading = false,
  icon,
  glow,
  disabled,
  children,
  ...props
}: ButtonProps) {
  const reduced = usePrefersReducedMotion();
  const isDisabled = disabled || loading;
  const isPrimary = (variant ?? "primary") === "primary";
  const showGlow = glow ?? isPrimary;
  return (
    <motion.button
      type={type}
      className={cn(
        buttonVariants({ variant, size }),
        showGlow && isPrimary ? "shadow-[var(--shadow-button-primary)]" : "",
        className,
      )}
      disabled={isDisabled}
      aria-busy={loading || undefined}
      whileHover={reduced || isDisabled ? undefined : { y: -1, scale: 1.01 }}
      whileTap={reduced || isDisabled ? undefined : { scale: 0.98, y: 0 }}
      transition={transitionFor(reduced, motionTiming.short)}
      {...props}
    >
      <span className="relative z-10 inline-flex items-center justify-center gap-2">
        <AnimatePresence initial={false} mode="wait">
          {loading ? (
            <motion.span
              key="loading"
              className="inline-flex"
              variants={iconSwapVariants}
              initial="initial"
              animate="animate"
              exit="exit"
              transition={transitionFor(reduced, motionTiming.short)}
            >
              <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
            </motion.span>
          ) : icon ? (
            <motion.span
              key="icon"
              className="inline-flex h-4 w-4 items-center justify-center"
              aria-hidden="true"
              variants={iconSwapVariants}
              initial="initial"
              animate="animate"
              exit="exit"
              transition={transitionFor(reduced, motionTiming.short)}
            >
              {icon}
            </motion.span>
          ) : null}
        </AnimatePresence>
        {children}
      </span>
    </motion.button>
  );
}

export function IconButton({
  label,
  children,
  ...props
}: Omit<ButtonProps, "size" | "children"> & { label: string; children: ReactNode }) {
  return (
    <Button size="icon" aria-label={label} {...props}>
      {children}
    </Button>
  );
}
