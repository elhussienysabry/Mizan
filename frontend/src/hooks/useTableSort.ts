import { useMemo, useState } from "react";

export function useTableSort<T>(items: T[], getters: Record<string, (item: T) => string | number>) {
  const [key, setKey] = useState<string | null>(null);
  const [direction, setDirection] = useState<"asc" | "desc">("asc");
  const sorted = useMemo(() => {
    if (!key || !getters[key]) {
      return items;
    }
    const getter = getters[key];
    return [...items].sort((left, right) => {
      const a = getter(left);
      const b = getter(right);
      if (a === b) {
        return 0;
      }
      const result = a > b ? 1 : -1;
      return direction === "asc" ? result : -result;
    });
  }, [direction, getters, items, key]);

  function toggle(nextKey: string) {
    if (key === nextKey) {
      setDirection((current) => (current === "asc" ? "desc" : "asc"));
      return;
    }
    setKey(nextKey);
    setDirection("asc");
  }

  return { sorted, key, direction, toggle };
}
