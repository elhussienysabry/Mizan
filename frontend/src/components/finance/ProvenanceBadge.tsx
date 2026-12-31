import { Badge } from "@/components/ui/badge";

export function ProvenanceBadge({ value }: { value: string | null | undefined }) {
  if (value === "engine_evaluated") {
    return <Badge tone="ok">engine_evaluated</Badge>;
  }
  if (value === "caller_declared") {
    return <Badge tone="warn">caller_declared</Badge>;
  }
  return <Badge>{value ?? "unknown"}</Badge>;
}
