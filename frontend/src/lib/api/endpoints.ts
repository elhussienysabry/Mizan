import { apiRequest, withQuery } from "@/lib/api/client";
import type {
  CanonicalizationRun,
  CanonicalizationRunCreate,
  CanonicalizationRunListItem,
  ComparisonListItem,
  ComparisonContext,
  ComparisonContextCreate,
  ComparisonResult,
  ComparisonUnit,
  ComparisonUnitCreate,
  EvidencePacket,
  EvidencePacketCreate,
  ExceptionCreated,
  ExceptionDetail,
  ExceptionList,
  FinancialAnalysisResult,
  FinancialCondition,
  HealthDatabase,
  HealthLive,
  HealthReady,
  IngestionRunCreated,
  IngestionRunCreate,
  IngestionRunDetail,
  IngestionRunListItem,
  IngestionRunPage,
  IngestionSource,
  IngestionTechnicalCondition,
  MatchingExecuteResult,
  MatchingFinalizeResult,
  MatchingOutcomesPage,
  MatchingRuleVersion,
  MatchingRuleVersionCreate,
  MatchingRuleVersionListItem,
  MatchingRunCreate,
  MatchingRunCreated,
  MatchingRunListItem,
  MatchingRunResult,
  MatchingRunSummary,
  PaginatedItems,
  StageOutcome,
  StageOutcomeList,
  OperationalStatus,
  SystemMetadata,
  TechnicalCondition,
  TechnicalConditionList,
  ValidationResult,
} from "@/lib/api/types";

export const api = {
  live: (signal?: AbortSignal) => apiRequest<HealthLive>("/health/live", { signal }),
  ready: (signal?: AbortSignal) =>
    apiRequest<HealthReady>("/health/ready", { signal, acceptStatuses: [503] }),
  database: (signal?: AbortSignal) => apiRequest<HealthDatabase>("/health/database", { signal }),
  metadata: (signal?: AbortSignal) => apiRequest<SystemMetadata>("/system/metadata", { signal }),
  operationalStatus: (signal?: AbortSignal) =>
    apiRequest<OperationalStatus>("/system/operational-status", { signal }),

  listIngestionSources: (signal?: AbortSignal) =>
    apiRequest<{ items: IngestionSource[] }>("/ingestion/sources", { signal }),
  listIngestionRuns: (
    filters: { q?: string; run_status?: string; limit: number; offset: number },
    signal?: AbortSignal,
  ) =>
    apiRequest<PaginatedItems<IngestionRunListItem>>(withQuery("/ingestion/runs", filters), {
      signal,
    }),
  createIngestionRun: (body: IngestionRunCreate) =>
    apiRequest<IngestionRunCreated>("/ingestion/runs", {
      method: "POST",
      body,
      timeoutMs: 120_000,
    }),
  getIngestionRun: (runId: string, signal?: AbortSignal) =>
    apiRequest<IngestionRunDetail>(`/ingestion/runs/${runId}`, { signal }),
  listIngestionRunsForSnapshot: (
    snapshotId: string,
    page: { limit: number; offset: number },
    signal?: AbortSignal,
  ) =>
    apiRequest<IngestionRunPage>(
      withQuery(`/ingestion/snapshots/${snapshotId}/runs`, page),
      { signal },
    ),
  listValidationResults: (
    runId: string,
    page: { limit: number; offset: number },
    signal?: AbortSignal,
  ) =>
    apiRequest<PaginatedItems<ValidationResult> & { run_id: string }>(
      withQuery(`/ingestion/runs/${runId}/validation-results`, page),
      { signal },
    ),
  listIngestionTechnicalConditions: (
    runId: string,
    page: { limit: number; offset: number },
    signal?: AbortSignal,
  ) =>
    apiRequest<PaginatedItems<IngestionTechnicalCondition> & { run_id: string }>(
      withQuery(`/ingestion/runs/${runId}/technical-conditions`, page),
      { signal },
    ),
  createCanonicalizationRun: (body: CanonicalizationRunCreate) =>
    apiRequest<CanonicalizationRun>("/canonicalization/runs", {
      method: "POST",
      body,
      timeoutMs: 120_000,
    }),
  getCanonicalizationRun: (runId: string, signal?: AbortSignal) =>
    apiRequest<CanonicalizationRun>(`/canonicalization/runs/${runId}`, { signal }),
  listCanonicalizationRuns: (
    filters: {
      q?: string;
      run_status?: string;
      ingestion_run_id?: string;
      limit: number;
      offset: number;
    },
    signal?: AbortSignal,
  ) =>
    apiRequest<PaginatedItems<CanonicalizationRunListItem>>(
      withQuery("/canonicalization/runs", filters),
      { signal },
    ),

  registerRuleVersion: (body: MatchingRuleVersionCreate) =>
    apiRequest<MatchingRuleVersion>("/matching-rule-versions", { method: "POST", body }),
  listMatchingRuleVersions: (
    filters: { q?: string; limit: number; offset: number },
    signal?: AbortSignal,
  ) =>
    apiRequest<PaginatedItems<MatchingRuleVersionListItem>>(
      withQuery("/matching-rule-versions", filters),
      { signal },
    ),
  getMatchingRuleVersion: (ruleVersionId: string, signal?: AbortSignal) =>
    apiRequest<MatchingRuleVersionListItem>(`/matching-rule-versions/${ruleVersionId}`, { signal }),
  createMatchingRun: (body: MatchingRunCreate) =>
    apiRequest<MatchingRunCreated>("/matching-runs", { method: "POST", body }),
  listMatchingRuns: (
    filters: { q?: string; run_status?: string; limit: number; offset: number },
    signal?: AbortSignal,
  ) => apiRequest<PaginatedItems<MatchingRunListItem>>(withQuery("/matching-runs", filters), { signal }),
  getMatchingRun: (runId: string, signal?: AbortSignal) =>
    apiRequest<MatchingRunSummary>(`/matching-runs/${runId}`, { signal }),
  getMatchingRunResult: (runId: string, signal?: AbortSignal) =>
    apiRequest<MatchingRunResult>(`/matching-runs/${runId}/result`, { signal }),
  listOutcomes: (
    runId: string,
    page: { limit: number; offset: number },
    signal?: AbortSignal,
  ) => apiRequest<MatchingOutcomesPage>(withQuery(`/matching-runs/${runId}/outcomes`, page), { signal }),
  listUnits: (
    runId: string,
    page: { limit: number; offset: number },
    signal?: AbortSignal,
  ) =>
    apiRequest<PaginatedItems<ComparisonUnit> & { matching_run_id: string }>(
      withQuery(`/matching-runs/${runId}/units`, page),
      { signal },
    ),
  executeMatchingRun: (runId: string, finalize: boolean) =>
    apiRequest<MatchingExecuteResult>(`/matching-runs/${runId}/execute`, {
      method: "POST",
      body: { finalize },
      timeoutMs: 120_000,
    }),
  finalizeMatchingRun: (runId: string, executionFailure?: string | null) =>
    apiRequest<MatchingFinalizeResult>(`/matching-runs/${runId}/finalize`, {
      method: "POST",
      body: { execution_failure: executionFailure ?? null },
    }),
  recordComparisonUnits: (runId: string, units: ComparisonUnitCreate[]) =>
    apiRequest<Record<string, unknown>>(`/matching-runs/${runId}/comparison-units`, {
      method: "POST",
      body: { units },
    }),
  recordEvidencePacket: (runId: string, body: EvidencePacketCreate) =>
    apiRequest<EvidencePacket>(`/matching-runs/${runId}/evidence-packets`, {
      method: "POST",
      body,
    }),
  listEvidencePackets: (
    runId: string,
    page: { limit: number; offset: number },
    signal?: AbortSignal,
  ) =>
    apiRequest<PaginatedItems<EvidencePacket> & { matching_run_id: string }>(
      withQuery(`/matching-runs/${runId}/evidence-packets`, page),
      { signal },
    ),
  getEvidencePacket: (runId: string, packetId: string, signal?: AbortSignal) =>
    apiRequest<EvidencePacket>(`/matching-runs/${runId}/evidence-packets/${packetId}`, {
      signal,
    }),
  analyzeFinancials: (runId: string) =>
    apiRequest<FinancialAnalysisResult>(`/matching-runs/${runId}/financial-analysis`, {
      method: "POST",
      timeoutMs: 60_000,
    }),
  listFinancialConditions: (
    runId: string,
    page: { limit: number; offset: number },
    signal?: AbortSignal,
  ) =>
    apiRequest<PaginatedItems<FinancialCondition> & { matching_run_id: string }>(
      withQuery(`/matching-runs/${runId}/financial-conditions`, page),
      { signal },
    ),

  createException: (conditionId: string, matchingRunId?: string | null) =>
    apiRequest<ExceptionCreated>("/exceptions", {
      method: "POST",
      body: { condition_id: conditionId, matching_run_id: matchingRunId ?? null },
    }),
  listExceptions: (
    filters: {
      matching_run_id?: string;
      condition_id?: string;
      boundary_outcome_id?: string;
      limit: number;
      offset: number;
    },
    signal?: AbortSignal,
  ) => apiRequest<ExceptionList>(withQuery("/exceptions", filters), { signal }),
  getException: (exceptionId: string, signal?: AbortSignal) =>
    apiRequest<ExceptionDetail>(`/exceptions/${exceptionId}`, { signal }),

  recordComparisonContext: (runId: string, body: ComparisonContextCreate) =>
    apiRequest<ComparisonContext>(`/matching-runs/${runId}/comparison-context`, {
      method: "POST",
      body,
    }),
  getComparisonContext: (runId: string, signal?: AbortSignal) =>
    apiRequest<ComparisonContext>(`/matching-runs/${runId}/comparison-context`, { signal }),
  createComparison: (body: {
    baseline_run_id: string;
    target_run_id: string;
    requested_boundaries: string[];
  }) =>
    apiRequest<ComparisonResult>("/comparisons", {
      method: "POST",
      body,
      timeoutMs: 60_000,
    }),
  getComparison: (comparisonId: string, signal?: AbortSignal) =>
    apiRequest<ComparisonResult>(`/comparisons/${comparisonId}`, { signal }),
  listComparisons: (
    filters: {
      input_identity?: string;
      q?: string;
      completion_state?: string;
      limit: number;
      offset: number;
    },
    signal?: AbortSignal,
  ) =>
    apiRequest<PaginatedItems<ComparisonListItem> & { input_identity?: string }>(
      withQuery("/comparisons", filters),
      { signal },
    ),

  listStageOutcomes: (
    filters: {
      matching_run_id?: string;
      stage_name?: string;
      subject_target_id?: string;
      limit: number;
      offset: number;
    },
    signal?: AbortSignal,
  ) => apiRequest<StageOutcomeList>(withQuery("/stage-outcomes", filters), { signal }),
  getStageOutcome: (id: string, signal?: AbortSignal) =>
    apiRequest<StageOutcome>(`/stage-outcomes/${id}`, { signal }),
  recordStageOutcome: (body: Record<string, unknown>) =>
    apiRequest<{ outcome: StageOutcome; reused_existing: boolean }>("/stage-outcomes", {
      method: "POST",
      body,
    }),
  listTechnicalConditions: (
    filters: {
      matching_run_id?: string;
      subject_target_id?: string;
      scope_kind?: string;
      limit: number;
      offset: number;
    },
    signal?: AbortSignal,
  ) =>
    apiRequest<TechnicalConditionList>(withQuery("/technical-conditions", filters), {
      signal,
    }),
  getTechnicalCondition: (id: string, signal?: AbortSignal) =>
    apiRequest<TechnicalCondition>(`/technical-conditions/${id}`, { signal }),
  recordTechnicalCondition: (body: Record<string, unknown>) =>
    apiRequest<{
      condition: TechnicalCondition;
      reused_existing: boolean;
      matching_run_id: string;
    }>("/technical-conditions", { method: "POST", body }),
};
