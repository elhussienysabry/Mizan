import { Badge } from "@/components/ui/badge";
import { provenanceLabel } from "@/lib/labels";

export function ProvenanceBadge({ value }: { value: string | null | undefined }) {
  const label = value ? `${provenanceLabel(value)} (${value})` : "Provenance not recorded";
  if (value === "engine_evaluated") {
    return <Badge tone="ok">{label}</Badge>;
  }
  if (value === "caller_declared") {
    return <Badge tone="warn">{label}</Badge>;
  }
  return <Badge>{label}</Badge>;
}
