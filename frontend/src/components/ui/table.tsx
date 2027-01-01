import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export function DataTable({
  headers,
  children,
  numericColumns = [],
  sortKey,
  sortDirection,
  onSort,
  sortKeys,
}: {
  headers: string[];
  children: ReactNode;
  numericColumns?: number[];
  sortKey?: string | null;
  sortDirection?: "asc" | "desc";
  onSort?: (key: string) => void;
  sortKeys?: string[];
}) {
  return (
    <div className="max-h-[28rem] overflow-auto rounded-[2px] border border-line bg-board-deep/40">
      <table className="min-w-full border-collapse text-left text-sm">
        <thead className="sticky top-0 z-10 bg-board-deep">
          <tr className="border-b border-line">
            {headers.map((header, index) => {
              const key = sortKeys?.[index];
              const sortable = Boolean(onSort && key);
              return (
                <th
                  key={header}
                  className={cn(
                    "px-3 py-2 font-medium text-ink-soft",
                    numericColumns.includes(index) ? "text-right" : "",
                  )}
                  aria-sort={
                    sortable && sortKey === key
                      ? sortDirection === "desc"
                        ? "descending"
                        : "ascending"
                      : sortable
                        ? "none"
                        : undefined
                  }
                >
                  {sortable ? (
                    <button
                      type="button"
                      className="inline-flex items-center gap-1 hover:text-ink"
                      onClick={() => onSort?.(key!)}
                    >
                      {header}
                      {sortKey === key ? (sortDirection === "desc" ? " ↓" : " ↑") : ""}
                    </button>
                  ) : (
                    header
                  )}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody className="[&_tr]:transition-colors [&_tr]:duration-150 [&_tr:hover]:bg-elevated/70 [&_tr[aria-selected=true]]:bg-accent/10 [&_tr[aria-selected=true]]:outline [&_tr[aria-selected=true]]:outline-1 [&_tr[aria-selected=true]]:outline-accent/40">
          {children}
        </tbody>
      </table>
    </div>
  );
}

export function Td({
  children,
  mono = false,
  numeric = false,
}: {
  children: ReactNode;
  mono?: boolean;
  numeric?: boolean;
}) {
  return (
    <td
      className={cn(
        "border-b border-line px-3 py-2 align-top",
        mono ? "font-mono text-xs" : "",
        numeric ? "text-right font-mono text-xs" : "",
      )}
    >
      {children}
    </td>
  );
}
