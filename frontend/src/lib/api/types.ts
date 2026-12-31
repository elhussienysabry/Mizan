export type PaginationMeta = {
  limit: number;
  offset: number;
  total: number;
  returned: number;
};

export type ApiErrorBody = {
  error: {
    code: string;
    message: string;
    correlation_id: string;
    details?: Record<string, unknown>;
  };
};

export type HealthLive = { status: string };
export type HealthReady = { status: string; database: { healthy: boolean } };
export type HealthDatabase = { healthy: boolean };

export type SystemMetadata = {
  name: string;
  version: string;
  interface: string;
  authentication: string;
  bind_host: string;
  cors_origins_configured: boolean;
  ingestion_root_configured: boolean;
  oq_006: string;
};

export type OperationalStatus = {
  database_healthy: boolean;
  open_ingestion_run_count: number;
  open_canonicalization_run_count: number;
  open_matching_run_count: number;
  automatic_retry: boolean;
  automatic_resume: boolean;
  interrupted_run_detection: string;
  open_run_notice: string;
};

export type IngestionRunCreate = {
  source_directory: string;
  snapshot_reference?: string | null;
  period_context?: Record<string, unknown> | null;
  snapshot_id?: string | null;
  rule_version_id?: string | null;
};

export type IngestionRunCreated = {
  run_id: string;
  snapshot_id: string;
  rule_version_id: string | null;
  snapshot_created: boolean;
  run_status: string;
  finalized: boolean;
  files_discovered: number;
  recognized_files: number;
  unsupported_files: number;
  files_passed: number;
  files_failed: number;
  raw_records_preserved: number;
  valid_records: number;
  invalid_records: number;
  rejected_records: number;
  released_records: number;
  technical_issue_count: number;
  observation_count: number;
};

export type IngestionRunRecord = {
  run_id: string;
  snapshot_id: string;
  rule_version_id: string | null;
  started_at: string | null;
  run_status: string;
  finalized_at: string | null;
  terminal?: boolean;
  open_run_notice?: string | null;
};

export type IngestionRunListItem = IngestionRunRecord & {
  snapshot_reference: string | null;
  rule_version_label: string;
};

export type IngestionSource = {
  relative_path: string;
  file_count: number;
  file_names: string[];
};

export type CanonicalizationRunListItem = {
  canonicalization_run_id: string;
  ingestion_run_id: string;
  mapping_version_id: string | null;
  started_at: string | null;
  run_status: string;
  finalized_at: string | null;
};

export type MatchingRunListItem = {
  matching_run_id: string;
  snapshot_id: string;
  snapshot_reference: string | null;
  ingestion_run_id: string;
  canonicalization_run_id: string;
  rule_version_id: string;
  rule_version_label: string;
  rule_version_provisional_label: string | null;
  declared_boundaries: string[];
  run_status: string;
  started_at: string | null;
  finalized_at: string | null;
};

export type MatchingRuleVersionListItem = {
  rule_version_id: string;
  version_label: string;
  configuration_format_version: string;
  provisional_label: string | null;
  declared_at: string | null;
  scopes: Array<{
    scope_id: string;
    gateway_id: string;
    bank_account_reference: string;
    source_files: MatchingRuleScopeFile[];
  }>;
};

export type ComparisonListItem = {
  comparison_id: string;
  input_identity: string;
  attempt_number?: number;
  baseline_run_id: string;
  target_run_id: string;
  requested_boundary_scope: string[];
  comparability_state: string;
  completion_state: string;
  inconsistency_status: string;
  created_at: string | null;
  failure_message: string | null;
};

export type IngestionRunDetail = {
  run: IngestionRunRecord;
  validation_result_count: number;
  technical_condition_count: number;
};

export type IngestionRunPage = {
  snapshot_id: string;
  items: IngestionRunRecord[];
  pagination: PaginationMeta;
};

export type ValidationResult = {
  result_id: string;
  run_id: string;
  snapshot_id: string;
  subject_kind: string;
  source_file_id: string | null;
  raw_record_id: string | null;
  outcome: string;
  recorded_at: string | null;
};

export type IngestionTechnicalCondition = {
  condition_id: string;
  run_id: string;
  snapshot_id: string;
  validation_result_id: string | null;
  finding_kind: string | null;
  stage: string | null;
  code: string | null;
  message: string | null;
  file_name_context: string | null;
  source_row_number: number | null;
  source_record_number: number | null;
  field_name: string | null;
  original_value: string | null;
  related_record_id: string | null;
  related_source_row_number: number | null;
  recorded_at: string | null;
};

export type CanonicalizationRunCreate = {
  ingestion_run_id: string;
  mapping_version_id?: string | null;
};

export type CanonicalizationRun = {
  canonicalization_run_id: string;
  ingestion_run_id: string;
  mapping_version_id: string | null;
  started_at: string | null;
  run_status: string;
  finalized_at: string | null;
  terminal?: boolean;
  open_run_notice?: string | null;
  finalized?: boolean;
  eligible_records?: number | null;
  successful_records?: number;
  failed_records?: number;
  canonical_records?: number;
};

export type MatchingRuleScopeFile = {
  supplied_file_name: string;
  source_category: string;
};

export type MatchingRuleScopeCreate = {
  scope_id: string;
  gateway_id: string;
  bank_account_reference: string;
  source_files: MatchingRuleScopeFile[];
};

export type MatchingRuleVersionCreate = {
  version_label: string;
  scopes: MatchingRuleScopeCreate[];
  provisional_label?: string | null;
};

export type MatchingRuleVersion = {
  rule_version_id: string;
  version_label: string;
  configuration_format_version: string;
  provisional_label: string | null;
  declared_at: string | null;
  reused_existing: boolean;
  scopes?: MatchingRuleVersionListItem["scopes"];
};

export type MatchingRunCreate = {
  snapshot_id: string;
  ingestion_run_id: string;
  canonicalization_run_id: string;
  rule_version_id: string;
  boundaries: string[];
};

export type MatchingRunCreated = {
  matching_run_id: string;
  snapshot_id: string;
  ingestion_run_id: string;
  canonicalization_run_id: string;
  rule_version_id: string;
  rule_version_label: string;
  boundaries: string[];
  run_status: string;
  started_at: string | null;
  finalized_at: string | null;
};

export type MatchingRunSummary = {
  matching_run_id: string;
  snapshot_id: string;
  ingestion_run_id: string;
  canonicalization_run_id: string;
  rule_version_id: string;
  rule_version_label: string;
  declared_boundaries: string[];
  run_status: string;
  started_at: string | null;
  finalized_at: string | null;
  terminal?: boolean;
  open_run_notice?: string | null;
  limitation_context: Record<string, unknown> | null;
  engine_evaluated_outcome_count: number;
  caller_declared_outcome_count: number;
  confirmed_match_count: number;
};

export type ComparisonUnitMember = {
  canonical_record_id: string;
  canonical_record_type: string;
  side: string;
};

export type ComparisonUnit = {
  comparison_unit_id: string;
  matching_run_id: string;
  boundary: string;
  composition: string;
  eligibility: string;
  eligibility_basis: string | null;
  recorded_at: string | null;
  members: ComparisonUnitMember[];
};

export type BoundaryOutcome = {
  boundary_outcome_id: string;
  matching_run_id: string;
  comparison_unit_id: string;
  boundary: string;
  disposition: string;
  disposition_provenance: string;
  reason_code: string | null;
  unresolved_marker: string | null;
  recorded_at: string | null;
  evidence_packet_id: string | null;
};

export type FinancialAmount = {
  amount_id: string;
  condition_id: string;
  amount_role: string;
  component_kind: string | null;
  amount_value: string | null;
  currency: string | null;
  availability: string;
};

export type FinancialCondition = {
  condition_id: string;
  matching_run_id: string;
  boundary_outcome_id: string;
  category: string;
  unresolved_marker: string | null;
  recorded_at?: string | null;
  amounts: FinancialAmount[];
};

export type TechnicalCondition = {
  condition_id: string;
  matching_run_id: string;
  subject_target_id: string;
  scope_kind: string;
  condition_code: string | null;
  unresolved_marker: string | null;
  recorded_at: string | null;
};

export type StageOutcome = {
  stage_outcome_id: string;
  matching_run_id: string;
  stage_name: string;
  subject_target_id: string;
  processing_outcome: string;
  reason_code: string | null;
  unresolved_marker: string | null;
  recorded_at: string | null;
};

export type ExceptionRecord = {
  exception_id: string;
  matching_run_id: string;
  condition_id: string;
  boundary_outcome_id: string;
  evidence_packet_id: string;
  condition_category: string;
  unresolved_marker: string | null;
  created_at: string | null;
};

export type MatchingRunResult = {
  run: MatchingRunSummary;
  units: ComparisonUnit[];
  outcomes: BoundaryOutcome[];
  financial_conditions: FinancialCondition[];
  technical_conditions: TechnicalCondition[];
  stage_outcomes: StageOutcome[];
  exceptions: ExceptionRecord[];
  eligibility_counts: Record<string, Record<string, number>>;
};

export type PaginatedItems<T> = {
  items: T[];
  pagination: PaginationMeta;
};

export type MatchingOutcomesPage = PaginatedItems<BoundaryOutcome> & {
  matching_run_id: string;
  engine_evaluated_outcome_count: number;
  caller_declared_outcome_count: number;
  confirmed_match_count: number;
};

export type MatchingExecuteResult = {
  matching_run_id: string;
  rule_version_id: string;
  run_status: string;
  summary: Record<string, unknown>;
};

export type MatchingFinalizeResult = {
  matching_run_id: string;
  run_status: string;
  finalized_at: string | null;
  limitation_context: Record<string, unknown> | null;
  outcome_ids: string[];
  total_units: number;
  eligible_units: number;
  undetermined_units: number;
  engine_evaluated_eligible_units: number;
  caller_declared_outcomes: number;
  evaluated_coverage_complete: boolean;
};

export type EvidencePacketCreate = {
  boundary_outcome_id: string;
  references?: Array<{
    target_kind: string;
    target_id: string;
    cited_location?: string | null;
    cited_value_context?: string | null;
  }>;
  markers?: Array<{
    marker_kind: string;
    marker_context: string;
    related_reference_index?: number | null;
  }>;
};

export type EvidencePacket = {
  evidence_packet_id: string;
  matching_run_id: string;
  boundary_outcome_id: string;
  assembled_at: string | null;
  references?: Array<{
    evidence_reference_id: string;
    target_kind: string;
    target_id: string;
    cited_location: string | null;
    cited_value_context: string | null;
  }>;
  markers?: Array<{
    evidence_marker_id: string;
    marker_kind: string;
    marker_context: string | null;
    related_reference_id: string | null;
  }>;
};

export type ComparisonUnitCreate = {
  boundary: string;
  composition: string;
  eligibility: string;
  eligibility_basis?: string | null;
  members: ComparisonUnitMember[];
};

export type FinancialAnalysisResult = {
  matching_run_id: string;
  reused_existing: boolean;
  conditions: FinancialCondition[];
  summary: Record<string, unknown>;
};

export type ExceptionList = PaginatedItems<ExceptionRecord> & {
  summary: { exceptions_total: number };
};

export type ExceptionDetail = {
  exception: ExceptionRecord;
  history: Array<{
    history_event_id: string;
    matching_run_id: string;
    exception_id: string;
    event_kind: string;
    recorded_at: string | null;
  }>;
};

export type ExceptionCreated = {
  exception: ExceptionRecord;
  creation_event: {
    history_event_id: string;
    matching_run_id: string;
    exception_id: string;
    event_kind: string;
    recorded_at: string | null;
  };
  reused_existing: boolean;
};

export type ComparisonContextCreate = {
  identity_definition: {
    identity_definition_ref: string;
    boundaries: Array<{
      boundary: string;
      anchor_side: string;
      anchor_member_role: string;
      anchor_reference_category?: string;
      anchor_reference_field?: string | null;
    }>;
  };
  boundary_evaluations: Array<{
    boundary: string;
    complete: boolean;
    reason?: string | null;
  }>;
};

export type ComparisonContextBoundary =
  ComparisonContextCreate["identity_definition"]["boundaries"][number];

export type ComparisonContext = {
  matching_run_id: string;
  identity_definition: {
    identity_definition_ref: string;
    boundaries: Record<string, ComparisonContextBoundary>;
  };
  boundary_evaluations: ComparisonContextCreate["boundary_evaluations"];
  reused_existing: boolean;
};

export type ComparisonResult = Record<string, unknown> & {
  comparison_id?: string | null;
  has_differences?: boolean;
  reused_existing?: boolean;
  items?: Array<Record<string, unknown>>;
  limitations?: Array<Record<string, unknown>>;
  technical_conditions?: Array<Record<string, unknown>>;
  condition_comparisons?: Array<Record<string, unknown>>;
  uncompared_groups?: Array<Record<string, unknown>>;
  excluded_boundaries?: Array<Record<string, unknown>>;
};

export type StageOutcomeList = PaginatedItems<StageOutcome>;
export type TechnicalConditionList = PaginatedItems<TechnicalCondition>;

export const BOUNDARIES = [
  { value: "orders_to_payments", label: "Orders ↔ Payments", deferred: false },
  {
    value: "payments_to_gateway_settlements",
    label: "Payments ↔ Gateway Settlements",
    deferred: false,
  },
  {
    value: "gateway_settlements_to_bank_transactions",
    label: "Gateway Settlements ↔ Bank Transactions",
    deferred: true,
  },
] as const;

export const SOURCE_CATEGORIES = [
  "Orders",
  "Payment Transactions",
  "Gateway Settlements",
] as const;
