import { Badge } from "@/components/ui/badge";

export function StatusBadge({ value }: { value: string | null | undefined }) {
  const status = value ?? "unknown";
  const normalized = status.toUpperCase();
  if (["COMPLETED", "FINALIZED", "READY", "LIVE", "PROCESSED", "HEALTHY"].includes(normalized)) {
    return <Badge tone="ok">{status}</Badge>;
  }
  if (["FAILED", "REJECTED", "UNAVAILABLE"].includes(normalized)) {
    return <Badge tone="danger">{status}</Badge>;
  }
  if (["RUNNING", "PARTIALLY_COMPLETED", "LIMITED_NOT_EXECUTED"].includes(normalized)) {
    return <Badge tone="warn">{status}</Badge>;
  }
  return <Badge tone="info">{status}</Badge>;
}
