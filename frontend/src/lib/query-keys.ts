export const queryKeys = {
  live: ["health", "live"] as const,
  ready: ["health", "ready"] as const,
  database: ["health", "database"] as const,
  metadata: ["system", "metadata"] as const,
  operationalStatus: ["system", "operational-status"] as const,
  ingestionRun: (id: string) => ["ingestion", "run", id] as const,
  ingestionSnapshotRuns: (id: string, offset: number) =>
    ["ingestion", "snapshot", id, offset] as const,
  validationResults: (id: string, offset: number) =>
    ["ingestion", "validation", id, offset] as const,
  ingestionConditions: (id: string, offset: number) =>
    ["ingestion", "conditions", id, offset] as const,
  canonicalizationRun: (id: string) => ["canonicalization", id] as const,
  matchingRun: (id: string) => ["matching", "run", id] as const,
  matchingResult: (id: string) => ["matching", "result", id] as const,
  matchingOutcomes: (id: string, offset: number) =>
    ["matching", "outcomes", id, offset] as const,
  matchingUnits: (id: string, offset: number) => ["matching", "units", id, offset] as const,
  evidencePackets: (id: string, offset: number) =>
    ["matching", "evidence", id, offset] as const,
  evidencePacket: (runId: string, packetId: string) =>
    ["matching", "evidence", runId, packetId] as const,
  comparisonContext: (id: string) => ["comparisons", "context", id] as const,
  financialConditions: (id: string, offset: number) =>
    ["matching", "financial", id, offset] as const,
  exceptions: (filters: Record<string, string | number | undefined>) =>
    ["exceptions", filters] as const,
  exception: (id: string) => ["exceptions", id] as const,
  comparison: (id: string) => ["comparisons", id] as const,
  comparisonAttempts: (identity: string, offset: number) =>
    ["comparisons", "attempts", identity, offset] as const,
  stageOutcomes: (filters: Record<string, string | number | undefined>) =>
    ["stage-outcomes", filters] as const,
  technicalConditions: (filters: Record<string, string | number | undefined>) =>
    ["technical-conditions", filters] as const,
};
