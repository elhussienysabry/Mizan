import { Menu, Scale, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { NAV_ITEMS, titleForPath } from "@/app/nav";
import { Button } from "@/components/ui/button";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { pageVariants, transitionFor } from "@/lib/motion";
import { cn } from "@/lib/utils";

export function AppShell() {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const title = titleForPath(location.pathname);
  const reduced = usePrefersReducedMotion();

  return (
    <div className="board-grid min-h-screen text-ink">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-50 focus:bg-paper focus:px-3 focus:py-2 focus:text-paper-ink"
      >
        Skip to content
      </a>
      <div className="flex min-h-screen">
        {open ? (
          <button
            type="button"
            aria-label="Close navigation overlay"
            className="fixed inset-0 z-30 bg-board-deep/60 md:hidden"
            onClick={() => setOpen(false)}
          />
        ) : null}
        <aside
          id="mobile-nav"
          className={cn(
            "fixed inset-y-0 left-0 z-40 w-64 border-r border-line bg-board-deep/95 text-ink transition-transform duration-200 md:static md:translate-x-0",
            open ? "translate-x-0" : "-translate-x-full md:translate-x-0",
          )}
        >
          <div className="flex items-center gap-3 border-b border-line px-4 py-5">
            <span className="flex h-9 w-9 items-center justify-center rounded-full border-2 border-ink">
              <Scale className="h-4 w-4" aria-hidden="true" />
            </span>
            <div>
              <p className="font-brand text-xl leading-none">MIZAN</p>
              <p className="mt-1 text-xs text-ink-soft">Finance Operations</p>
            </div>
          </div>
          <nav aria-label="Primary" className="grid gap-1 p-3">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === "/"}
                  onClick={() => setOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-2 rounded-[2px] px-3 py-2 text-sm transition-colors duration-150",
                      isActive ? "bg-accent text-note-ink" : "text-ink-soft hover:bg-elevated hover:text-ink",
                    )
                  }
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                  {item.label}
                </NavLink>
              );
            })}
          </nav>
        </aside>
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-board/90 px-4 py-3 backdrop-blur-sm md:px-6">
            <div>
              <p className="font-script text-lg leading-none text-accent">Local workspace</p>
              <p className="font-display text-lg font-semibold">{title}</p>
            </div>
            <div className="flex items-center gap-3">
              <p className="hidden text-xs text-ink-soft md:block">API on loopback · no authentication</p>
              <Button
                className="md:hidden"
                variant="secondary"
                size="sm"
                aria-expanded={open}
                aria-controls="mobile-nav"
                onClick={() => setOpen((value) => !value)}
              >
                {open ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
                <span className="sr-only">{open ? "Close navigation" : "Open navigation"}</span>
              </Button>
            </div>
          </header>
          <main id="main" className="min-w-0 flex-1 overflow-x-hidden overflow-y-auto p-4 md:p-6">
            <AnimatePresence mode="wait">
              <motion.div
                key={location.pathname}
                variants={pageVariants}
                initial="initial"
                animate="animate"
                exit="exit"
                transition={transitionFor(reduced, 0.32)}
              >
                <Outlet />
              </motion.div>
            </AnimatePresence>
          </main>
        </div>
      </div>
    </div>
  );
}
