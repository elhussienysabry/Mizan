import { Search } from "lucide-react";
import { motion } from "motion/react";
import { useMemo, useState, type ReactNode } from "react";
import { Input } from "@/components/ui/input";
import { DataTable } from "@/components/ui/table";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { motionTiming, transitionFor } from "@/lib/motion";

export function SearchableDataTable({
  headers,
  rows,
  emptyTitle = "No rows match this search",
  numericColumns,
}: {
  headers: string[];
  rows: Array<{ id: string; searchText: string; cells: ReactNode }>;
  emptyTitle?: string;
  numericColumns?: number[];
}) {
  const reduced = usePrefersReducedMotion();
  const [query, setQuery] = useState("");
  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) {
      return rows;
    }
    return rows.filter((row) => row.searchText.toLowerCase().includes(needle));
  }, [query, rows]);

  return (
    <div className="grid gap-3">
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted" aria-hidden="true" />
        <Input
          aria-label="Search table"
          placeholder="Search this table"
          className="pl-8"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
      </div>
      <motion.p
        key={filtered.length}
        className="text-xs text-muted"
        initial={reduced ? false : { opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={transitionFor(reduced, motionTiming.short)}
      >
        {filtered.length} matching row{filtered.length === 1 ? "" : "s"}
      </motion.p>
      {filtered.length === 0 ? (
        <p className="text-sm text-ink-soft">{emptyTitle}</p>
      ) : (
        <DataTable headers={headers} numericColumns={numericColumns}>
          {filtered.map((row) => row.cells)}
        </DataTable>
      )}
    </div>
  );
}
