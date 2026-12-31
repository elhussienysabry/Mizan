import { useState } from "react";

export function usePage(limit = 50) {
  const [offset, setOffset] = useState(0);
  return {
    limit,
    offset,
    setOffset,
    reset: () => setOffset(0),
    next: (total: number) =>
      setOffset((current) => (current + limit < total ? current + limit : current)),
    previous: () => setOffset((current) => Math.max(current - limit, 0)),
  };
}
