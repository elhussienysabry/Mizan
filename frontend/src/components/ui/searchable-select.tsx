import { ChevronDown } from "lucide-react";
import { useEffect, useId, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/states";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { dropdownVariants, motionTiming, transitionFor } from "@/lib/motion";
import { cn } from "@/lib/utils";

export type SearchableOption = {
  id: string;
  label: string;
  description?: string;
  meta?: string;
};

export function SearchableSelect({
  id,
  label,
  value,
  selectedLabel,
  placeholder = "Search by name, date, or status",
  options,
  query,
  onQueryChange,
  onChange,
  loading,
  error,
  emptyTitle = "No matching records",
  disabled,
}: {
  id: string;
  label: string;
  value: string;
  selectedLabel?: string;
  placeholder?: string;
  options: SearchableOption[];
  query: string;
  onQueryChange: (value: string) => void;
  onChange: (id: string) => void;
  loading?: boolean;
  error?: string;
  emptyTitle?: string;
  disabled?: boolean;
}) {
  const listId = useId();
  const reduced = usePrefersReducedMotion();
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const rootRef = useRef<HTMLDivElement | null>(null);
  const selected = useMemo(() => options.find((item) => item.id === value), [options, value]);

  useEffect(() => {
    const onPointer = (event: MouseEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    window.addEventListener("mousedown", onPointer);
    return () => window.removeEventListener("mousedown", onPointer);
  }, []);

  const choose = (next: string) => {
    onChange(next);
    setOpen(false);
  };

  return (
    <div ref={rootRef} className="relative grid gap-1">
      <label htmlFor={id} className="text-sm font-medium">
        {label}
      </label>
      <button
        id={id}
        type="button"
        role="combobox"
        aria-expanded={open}
        aria-controls={listId}
        aria-autocomplete="list"
        disabled={disabled}
        className={cn(
          "flex min-h-9 w-full items-center justify-between rounded-[2px] border border-line bg-board-deep px-3 text-left text-sm transition-[border-color,box-shadow,background-color] duration-150",
          disabled ? "opacity-50" : "hover:border-line-strong hover:bg-surface",
          open ? "border-accent/50 shadow-[var(--shadow-soft)]" : "",
        )}
        onClick={() => setOpen((current) => !current)}
        onKeyDown={(event) => {
          if (event.key === "ArrowDown") {
            event.preventDefault();
            setOpen(true);
            setActive((current) => Math.min(current + 1, Math.max(options.length - 1, 0)));
          }
          if (event.key === "ArrowUp") {
            event.preventDefault();
            setActive((current) => Math.max(current - 1, 0));
          }
          if (event.key === "Enter" && open && options[active]) {
            event.preventDefault();
            choose(options[active].id);
          }
          if (event.key === "Escape") {
            setOpen(false);
          }
        }}
      >
        <span className={value ? "text-ink" : "text-muted"}>
          {selected?.label || selectedLabel || (value ? "Selected record" : placeholder)}
        </span>
        <motion.span
          aria-hidden="true"
          className="text-muted"
          animate={{ rotate: open ? 180 : 0 }}
          transition={transitionFor(reduced, motionTiming.short)}
        >
          <ChevronDown className="h-4 w-4" />
        </motion.span>
      </button>
      {value ? (
        <Button
          type="button"
          variant="ghost"
          size="sm"
          className="justify-self-start"
          onClick={() => onChange("")}
        >
          Clear selection
        </Button>
      ) : null}
      <AnimatePresence>
        {open ? (
          <motion.div
            id={listId}
            role="listbox"
            className="absolute top-full z-30 mt-1 w-full rounded-[2px] border border-line bg-surface p-2 shadow-[var(--shadow-lift)]"
            variants={dropdownVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            transition={transitionFor(reduced, motionTiming.control)}
          >
            <Input
              aria-label={`Search ${label}`}
              value={query}
              placeholder={placeholder}
              onChange={(event) => onQueryChange(event.target.value)}
            />
            {loading ? (
              <div className="mt-2 grid gap-2 px-1 py-2" role="status">
                <Skeleton className="h-8 w-full" />
                <Skeleton className="h-8 w-5/6" />
                <p className="text-sm text-ink-soft">Loading records…</p>
              </div>
            ) : null}
            {error ? (
              <p role="alert" className="px-2 py-3 text-sm text-danger">
                {error}
              </p>
            ) : null}
            {!loading && !error && options.length === 0 ? (
              <p className="px-2 py-3 text-sm text-ink-soft">{emptyTitle}</p>
            ) : null}
            <ul className="mt-2 max-h-64 overflow-auto">
              {options.map((option, index) => (
                <li key={option.id}>
                  <button
                    type="button"
                    role="option"
                    aria-selected={option.id === value}
                    className={cn(
                      "w-full rounded-[2px] px-2 py-2 text-left",
                      index === active || option.id === value ? "bg-elevated" : "hover:bg-elevated",
                    )}
                    onMouseEnter={() => setActive(index)}
                    onClick={() => choose(option.id)}
                  >
                    <p className="text-sm text-ink">{option.label}</p>
                    {option.description ? (
                      <p className="text-xs text-ink-soft">{option.description}</p>
                    ) : null}
                    {option.meta ? <p className="text-xs text-muted">{option.meta}</p> : null}
                  </button>
                </li>
              ))}
            </ul>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
}
