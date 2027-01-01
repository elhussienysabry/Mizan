import { AnimatePresence, motion } from "motion/react";
import type { ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { breadcrumbVariants, motionTiming, transitionFor } from "@/lib/motion";

export function PageHeader({
  title,
  description,
  crumbs,
  actions,
  kicker,
}: {
  title: string;
  description?: string;
  crumbs?: Array<{ label: string; to?: string }>;
  actions?: ReactNode;
  kicker?: string;
}) {
  const reduced = usePrefersReducedMotion();
  const location = useLocation();
  return (
    <header className="mb-6">
      {crumbs && crumbs.length > 0 ? (
        <AnimatePresence mode="wait">
          <motion.nav
            key={location.pathname}
            aria-label="Breadcrumb"
            className="mb-2 text-xs text-muted"
            variants={breadcrumbVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            transition={transitionFor(reduced, motionTiming.control)}
          >
            {crumbs.map((crumb, index) => (
              <span key={`${crumb.label}-${index}`}>
                {index > 0 ? " / " : null}
                {crumb.to ? (
                  <Link className="transition-colors duration-150 hover:text-ink" to={crumb.to}>
                    {crumb.label}
                  </Link>
                ) : (
                  crumb.label
                )}
              </span>
            ))}
          </motion.nav>
        </AnimatePresence>
      ) : null}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          {kicker ? <p className="font-script text-xl text-accent">{kicker}</p> : null}
          <h1 className="font-display text-3xl font-semibold tracking-tight text-ink">{title}</h1>
          {description ? <p className="mt-2 max-w-3xl text-sm leading-6 text-ink-soft">{description}</p> : null}
        </div>
        {actions}
      </div>
    </header>
  );
}
