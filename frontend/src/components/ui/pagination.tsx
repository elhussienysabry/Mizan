import { Button } from "@/components/ui/button";
import type { PaginationMeta } from "@/lib/api/types";

export function PaginationBar({
  pagination,
  onPrevious,
  onNext,
}: {
  pagination: PaginationMeta;
  onPrevious: () => void;
  onNext: () => void;
}) {
  const start = pagination.total === 0 ? 0 : pagination.offset + 1;
  const end = pagination.offset + pagination.returned;
  return (
    <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-sm text-muted">
      <p>
        Showing {start}–{end} of {pagination.total}
      </p>
      <div className="flex gap-2">
        <Button variant="secondary" size="sm" onClick={onPrevious} disabled={pagination.offset === 0}>
          Previous
        </Button>
        <Button
          variant="secondary"
          size="sm"
          onClick={onNext}
          disabled={pagination.offset + pagination.returned >= pagination.total}
        >
          Next
        </Button>
      </div>
    </div>
  );
}
