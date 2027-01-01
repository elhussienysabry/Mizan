import { ChevronDown, Menu, PanelLeftClose, PanelLeftOpen, Scale, X } from "lucide-react";
import { AnimatePresence, LayoutGroup, motion } from "motion/react";
import { useRef, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { NAV_GROUPS, titleForPath } from "@/app/nav";
import { Button, IconButton } from "@/components/ui/button";
import { useFocusTrap } from "@/hooks/useFocusTrap";
import { useMediaQuery } from "@/hooks/useMediaQuery";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import {
  expandVariants,
  mobileNavVariants,
  motionTiming,
  overlayVariants,
  pageVariants,
  sidebarLabelVariants,
  tooltipVariants,
  transitionFor,
} from "@/lib/motion";
import { cn } from "@/lib/utils";

function readCollapsed(): boolean {
  try {
    return sessionStorage.getItem("mizan.sidebar.collapsed") === "1";
  } catch {
    return false;
  }
}

export function AppShell() {
  const [open, setOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(readCollapsed);
  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>({
    operations: true,
    investigation: true,
    technical: true,
  });
  const [tooltip, setTooltip] = useState<{ label: string; top: number; left: number } | null>(null);
  const location = useLocation();
  const title = titleForPath(location.pathname);
  const reduced = usePrefersReducedMotion();
  const desktop = useMediaQuery("(min-width: 768px)");
  const mobileNavRef = useRef<HTMLElement | null>(null);
  useFocusTrap(open && !desktop, mobileNavRef, () => setOpen(false));

  const toggleCollapsed = () => {
    setTooltip(null);
    setCollapsed((value) => {
      const next = !value;
      try {
        sessionStorage.setItem("mizan.sidebar.collapsed", next ? "1" : "0");
      } catch {
        // The in-memory preference still applies if storage is unavailable.
      }
      return next;
    });
  };

  const showLabels = !desktop || !collapsed;

  const showCollapsedTooltip = (label: string, target: HTMLElement) => {
    if (!collapsed || !desktop) {
      return;
    }
    const box = target.getBoundingClientRect();
    setTooltip({
      label,
      top: box.top,
      left: box.right + 10,
    });
  };

  return (
    <div className="board-grid min-h-screen text-ink">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-50 focus:bg-paper focus:px-3 focus:py-2 focus:text-paper-ink"
      >
        Skip to content
      </a>
      <div className="flex min-h-screen">
        <AnimatePresence>
          {open && !desktop ? (
            <motion.button
              type="button"
              aria-label="Close navigation overlay"
              className="fixed inset-0 z-30 bg-board-deep/60 md:hidden"
              variants={overlayVariants}
              initial="initial"
              animate="animate"
              exit="exit"
              transition={transitionFor(reduced, motionTiming.short)}
              onClick={() => setOpen(false)}
            />
          ) : null}
        </AnimatePresence>
        <motion.aside
          id="mobile-nav"
          ref={mobileNavRef}
          className="fixed inset-y-0 left-0 z-40 flex flex-col border-r border-line bg-board-deep/95 text-ink md:static"
          initial={false}
          animate={
            desktop
              ? { x: 0, width: collapsed ? 76 : 256 }
              : { x: open ? 0 : "-100%", width: 256 }
          }
          variants={desktop ? undefined : mobileNavVariants}
          transition={transitionFor(reduced, motionTiming.collapse)}
        >
          <div
            className={cn(
              "flex items-center gap-3 border-b border-line px-4 py-5",
              collapsed && desktop ? "justify-center px-2" : "",
            )}
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-full border-2 border-ink">
              <Scale className="h-4 w-4" aria-hidden="true" />
            </span>
            <AnimatePresence initial={false}>
              {showLabels ? (
                <motion.div
                  variants={sidebarLabelVariants}
                  initial="initial"
                  animate="animate"
                  exit="exit"
                  transition={transitionFor(reduced, motionTiming.short)}
                >
                  <p className="font-brand text-xl leading-none">MIZAN</p>
                  <p className="mt-1 text-xs text-ink-soft">Finance Operations</p>
                </motion.div>
              ) : null}
            </AnimatePresence>
          </div>
          <LayoutGroup>
            <nav
              aria-label="Primary"
              className="relative grid flex-1 content-start gap-2 overflow-y-auto p-3"
            >
              {NAV_GROUPS.map((group) => {
                const groupOpen = expandedGroups[group.id] ?? true;
                return (
                  <div key={group.id} className="grid gap-1">
                    {showLabels ? (
                      <button
                        type="button"
                        className="flex items-center justify-between px-3 py-1 text-[11px] uppercase tracking-[0.14em] text-muted transition-colors duration-150 hover:text-ink"
                        aria-expanded={groupOpen}
                        onClick={() =>
                          setExpandedGroups((current) => ({ ...current, [group.id]: !groupOpen }))
                        }
                      >
                        {group.label}
                        <motion.span
                          animate={{ rotate: groupOpen ? 0 : -90 }}
                          transition={transitionFor(reduced, motionTiming.short)}
                        >
                          <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
                        </motion.span>
                      </button>
                    ) : null}
                    <AnimatePresence initial={false}>
                      {!showLabels || groupOpen ? (
                        <motion.div
                          className="grid gap-1 overflow-hidden"
                          variants={expandVariants}
                          initial={reduced || !showLabels ? false : "initial"}
                          animate="animate"
                          exit="exit"
                          transition={transitionFor(reduced, motionTiming.collapse)}
                        >
                          {group.items.map((item) => {
                            const Icon = item.icon;
                            return (
                              <NavLink
                                key={item.to}
                                to={item.to}
                                end={item.to === "/"}
                                onClick={() => setOpen(false)}
                                onMouseEnter={(event) => {
                                  showCollapsedTooltip(item.label, event.currentTarget);
                                }}
                                onMouseLeave={() => setTooltip(null)}
                                onFocus={(event) => {
                                  showCollapsedTooltip(item.label, event.currentTarget);
                                }}
                                onBlur={() => setTooltip(null)}
                                className={({ isActive }) =>
                                  cn(
                                    "relative flex items-center gap-2 rounded-[2px] px-3 py-2 text-sm transition-colors duration-150",
                                    collapsed && desktop ? "justify-center px-0" : "",
                                    isActive
                                      ? "text-note-ink"
                                      : "text-ink-soft hover:bg-elevated hover:text-ink",
                                  )
                                }
                              >
                                {({ isActive }) => (
                                  <>
                                    {isActive ? (
                                      <motion.span
                                        layoutId="nav-active-indicator"
                                        className="absolute inset-0 rounded-[2px] bg-accent shadow-[var(--shadow-button-primary)]"
                                        transition={transitionFor(reduced, motionTiming.collapse)}
                                      />
                                    ) : null}
                                    <Icon className="relative z-10 h-4 w-4 shrink-0" aria-hidden="true" />
                                    <span className={cn("relative z-10", collapsed && desktop ? "sr-only" : "")}>
                                      {item.label}
                                    </span>
                                  </>
                                )}
                              </NavLink>
                            );
                          })}
                        </motion.div>
                      ) : null}
                    </AnimatePresence>
                  </div>
                );
              })}
            </nav>
          </LayoutGroup>
          <div className="border-t border-line p-2">
            <div className="md:hidden">
              <IconButton label="Close navigation drawer" variant="ghost" onClick={() => setOpen(false)}>
                <X className="h-4 w-4" />
              </IconButton>
            </div>
            <div className="hidden md:block">
              <Button
                variant="ghost"
                size={collapsed ? "icon" : "sm"}
                className="w-full"
                aria-pressed={collapsed}
                aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
                onClick={toggleCollapsed}
              >
                {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
                {collapsed ? null : "Collapse"}
              </Button>
            </div>
          </div>
          <AnimatePresence>
            {collapsed && desktop && tooltip ? (
              <motion.p
                role="tooltip"
                className="pointer-events-none fixed z-50 rounded-[2px] border border-line bg-surface px-2 py-1 text-xs text-ink shadow-[var(--shadow-lift)]"
                style={{ top: tooltip.top, left: tooltip.left }}
                variants={tooltipVariants}
                initial="initial"
                animate="animate"
                exit="exit"
                transition={transitionFor(reduced, motionTiming.short)}
              >
                {tooltip.label}
              </motion.p>
            ) : null}
          </AnimatePresence>
        </motion.aside>
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-board/90 px-4 py-3 backdrop-blur-sm md:px-6">
            <div>
              <p className="font-script text-lg leading-none text-accent">Local workspace</p>
              <AnimatePresence mode="wait">
                <motion.p
                  key={title}
                  className="font-display text-lg font-semibold"
                  initial={reduced ? false : { opacity: 0, y: 4 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={reduced ? undefined : { opacity: 0, y: -4 }}
                  transition={transitionFor(reduced, motionTiming.control)}
                >
                  {title}
                </motion.p>
              </AnimatePresence>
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
                initial={reduced ? false : "initial"}
                animate="animate"
                exit="exit"
                transition={transitionFor(reduced, motionTiming.page)}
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
