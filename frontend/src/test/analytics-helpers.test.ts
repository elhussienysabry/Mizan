import {
  confirmedEngineMatches,
  engineEvaluatedOutcomes,
  filterOutcomes,
} from "@/lib/analytics";
import type { BoundaryOutcome } from "@/lib/api/types";

const outcomes: BoundaryOutcome[] = [
  {
    boundary_outcome_id: "1",
    matching_run_id: "run",
    comparison_unit_id: "u1",
    boundary: "orders_to_payments",
    disposition: "Confirmed Match",
    disposition_provenance: "engine_evaluated",
    reason_code: null,
    unresolved_marker: null,
    recorded_at: "2026-12-31T19:11:46+02:00",
    evidence_packet_id: null,
  },
  {
    boundary_outcome_id: "2",
    matching_run_id: "run",
    comparison_unit_id: "u2",
    boundary: "orders_to_payments",
    disposition: "Confirmed Match",
    disposition_provenance: "caller_declared",
    reason_code: null,
    unresolved_marker: null,
    recorded_at: "2026-12-30T19:11:46+02:00",
    evidence_packet_id: null,
  },
];

describe("analytics helpers", () => {
  it("never counts caller-declared outcomes as confirmed engine matches", () => {
    expect(confirmedEngineMatches(outcomes)).toBe(1);
    expect(engineEvaluatedOutcomes(outcomes)).toHaveLength(1);
  });

  it("applies boundary, provenance, and date filters together", () => {
    const filtered = filterOutcomes(outcomes, {
      runId: "run",
      boundary: "orders_to_payments",
      provenance: "engine_evaluated",
      status: "",
      from: "2026-12-31",
      to: "2026-12-31",
    });
    expect(filtered).toHaveLength(1);
    expect(filtered[0]?.boundary_outcome_id).toBe("1");
  });
});
