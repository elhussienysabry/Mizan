import { useMemo, useState, type ReactNode } from "react";
import { Input } from "@/components/ui/input";
import { DataTable } from "@/components/ui/table";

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
      <Input
        aria-label="Search table"
        placeholder="Search this table"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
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
