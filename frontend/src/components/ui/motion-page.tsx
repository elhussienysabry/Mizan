import { Children, type ReactNode } from "react";
import { motion } from "motion/react";
import { StaggerContext } from "@/components/ui/stagger-context";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import {
  cardVariants,
  motionTiming,
  nestedStaggerContainer,
  staggerContainer,
  transitionFor,
} from "@/lib/motion";
import { cn } from "@/lib/utils";

function StaggerList({
  children,
  className,
  nested = false,
}: {
  children: ReactNode;
  className?: string;
  nested?: boolean;
}) {
  const reduced = usePrefersReducedMotion();
  return (
    <StaggerContext.Provider value>
      <motion.div
        className={cn(className)}
        variants={nested ? nestedStaggerContainer : staggerContainer}
        initial={reduced ? false : "initial"}
        animate="animate"
      >
        {Children.map(children, (child) =>
          child == null ? null : (
            <motion.div
              variants={cardVariants}
              transition={transitionFor(reduced, nested ? motionTiming.collapse : motionTiming.normal)}
            >
              {child}
            </motion.div>
          ),
        )}
      </motion.div>
    </StaggerContext.Provider>
  );
}

export function MotionPage({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return <StaggerList className={className}>{children}</StaggerList>;
}

export function MotionStagger({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <StaggerList className={className} nested>
      {children}
    </StaggerList>
  );
}
