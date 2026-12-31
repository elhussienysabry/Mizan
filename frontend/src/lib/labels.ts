import type {
  CanonicalizationRunListItem,
  ComparisonListItem,
  IngestionRunListItem,
  MatchingRuleVersionListItem,
  MatchingRunListItem,
} from "@/lib/api/types";

export function formatWhen(value: string | null | undefined): string {
  if (!value) {
    return "time not recorded";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString();
}

export function statusLabel(status: string): string {
  const labels: Record<string, string> = {
    RUNNING: "In progress",
    COMPLETED: "Completed",
    PARTIALLY_COMPLETED: "Completed with limitations",
    FAILED: "Failed",
    open: "Open",
    finalized: "Finalized",
    Completed: "Completed",
    Refused: "Refused",
    Failed: "Failed",
    live: "Live",
    ready: "Ready",
    unavailable: "Unavailable",
  };
  return labels[status] ?? status;
}

export function boundaryLabel(value: string): string {
  const labels: Record<string, string> = {
    orders_to_payments: "Orders to payments",
    payments_to_gateway_settlements: "Payments to gateway settlements",
    gateway_settlements_to_bank_transactions: "Gateway settlements to bank transactions",
  };
  return labels[value] ?? value;
}

export function matchingRunLabel(run: MatchingRunListItem): string {
  const batch = run.snapshot_reference?.trim() || "Untitled batch";
  return `${run.rule_version_label} · ${batch}`;
}

export function matchingRunDescription(run: MatchingRunListItem): string {
  const boundaries = run.declared_boundaries.map(boundaryLabel).join(", ") || "No boundaries recorded";
  return `${statusLabel(run.run_status)} · started ${formatWhen(run.started_at)} · ${boundaries}`;
}

export function ingestionRunLabel(run: IngestionRunListItem): string {
  return run.snapshot_reference?.trim() || "Untitled ingestion batch";
}

export function ingestionRunDescription(run: IngestionRunListItem): string {
  return `${statusLabel(run.run_status)} · ${run.rule_version_label} · started ${formatWhen(run.started_at)}`;
}

export function ruleVersionLabel(rule: MatchingRuleVersionListItem): string {
  return rule.provisional_label?.trim()
    ? `${rule.version_label} · ${rule.provisional_label}`
    : rule.version_label;
}

export function ruleVersionDescription(rule: MatchingRuleVersionListItem): string {
  const scopes = rule.scopes
    .map((scope) => `${scope.gateway_id} / ${scope.bank_account_reference}`)
    .join("; ");
  return `${scopes || "No scopes recorded"} · declared ${formatWhen(rule.declared_at)}`;
}

export function canonicalizationLabel(run: CanonicalizationRunListItem): string {
  return `Canonicalization · ${statusLabel(run.run_status)} · ${formatWhen(run.started_at)}`;
}

export function comparisonLabel(item: ComparisonListItem): string {
  return `Comparison · ${statusLabel(item.completion_state)} · ${formatWhen(item.created_at)}`;
}

export function comparisonDescription(item: ComparisonListItem): string {
  const boundaries = item.requested_boundary_scope.map(boundaryLabel).join(", ");
  return `${item.comparability_state} · ${boundaries || "boundaries not recorded"}`;
}

export function exceptionLabel(category: string, createdAt: string | null): string {
  return `${category.replaceAll("_", " ")} · ${formatWhen(createdAt)}`;
}

export function provenanceLabel(value: string | null | undefined): string {
  if (value === "engine_evaluated") {
    return "Engine-evaluated";
  }
  if (value === "caller_declared") {
    return "Caller-declared";
  }
  return value ?? "Provenance not recorded";
}

export function financialCategoryLabel(value: string): string {
  const labels: Record<string, string> = {
    amount_difference_observed: "Amount difference observed",
    missing_counterpart_observed: "Missing counterpart observed",
    ambiguous_relationship_unresolved: "Ambiguous relationship unresolved",
  };
  return labels[value] ?? value.replaceAll("_", " ");
}
