import {
  ingestionRunLabel,
  matchingRunDescription,
  matchingRunLabel,
  ruleVersionLabel,
} from "@/lib/labels";
import type { IngestionRunListItem, MatchingRuleVersionListItem, MatchingRunListItem } from "@/lib/api/types";

const matching: MatchingRunListItem = {
  matching_run_id: "11111111-1111-4111-8111-111111111111",
  snapshot_id: "22222222-2222-4222-8222-222222222222",
  snapshot_reference: "northstar-january",
  ingestion_run_id: "33333333-3333-4333-8333-333333333333",
  canonicalization_run_id: "44444444-4444-4444-8444-444444444444",
  rule_version_id: "55555555-5555-4555-8555-555555555555",
  rule_version_label: "northstar-v1",
  rule_version_provisional_label: null,
  declared_boundaries: ["orders_to_payments"],
  run_status: "COMPLETED",
  started_at: "2026-12-31T10:00:00+00:00",
  finalized_at: "2026-12-31T11:00:00+00:00",
};

describe("human-readable labels", () => {
  it("builds operator labels from stored business fields", () => {
    expect(matchingRunLabel(matching)).toBe("northstar-v1 · northstar-january");
    expect(matchingRunDescription(matching)).toContain("Completed");
    expect(matchingRunLabel(matching)).not.toContain(matching.matching_run_id);
  });

  it("falls back to an untitled batch name without inventing a sequence", () => {
    const ingestion: IngestionRunListItem = {
      run_id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
      snapshot_id: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
      rule_version_id: "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
      started_at: "2026-12-31T10:00:00+00:00",
      run_status: "finalized",
      finalized_at: "2026-12-31T10:05:00+00:00",
      snapshot_reference: null,
      rule_version_label: "ingestion-validation-1",
    };
    expect(ingestionRunLabel(ingestion)).toBe("Untitled ingestion batch");
  });

  it("uses the stored rule version label", () => {
    const rule: MatchingRuleVersionListItem = {
      rule_version_id: "dddddddd-dddd-4ddd-8ddd-dddddddddddd",
      version_label: "northstar-v1",
      configuration_format_version: "1",
      provisional_label: null,
      declared_at: "2026-12-31T09:00:00+00:00",
      scopes: [],
    };
    expect(ruleVersionLabel(rule)).toBe("northstar-v1");
  });
});
