import { Badge } from "@/components/ui/badge";
import { statusLabel } from "@/lib/labels";

export function StatusBadge({ value }: { value: string | null | undefined }) {
  const status = value ?? "unknown";
  const label = statusLabel(status);
  const normalized = status.toUpperCase();
  if (["COMPLETED", "FINALIZED", "READY", "LIVE", "PROCESSED", "HEALTHY"].includes(normalized)) {
    return (
      <Badge tone="ok" title={status}>
        {label}
      </Badge>
    );
  }
  if (["FAILED", "REJECTED", "UNAVAILABLE"].includes(normalized)) {
    return (
      <Badge tone="danger" title={status}>
        {label}
      </Badge>
    );
  }
  if (["RUNNING", "PARTIALLY_COMPLETED", "LIMITED_NOT_EXECUTED"].includes(normalized)) {
    return (
      <Badge tone="warn" title={status}>
        {label}
      </Badge>
    );
  }
  return (
    <Badge tone="info" title={status}>
      {label}
    </Badge>
  );
}
