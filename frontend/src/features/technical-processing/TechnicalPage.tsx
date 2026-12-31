import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { RunSelector } from "@/components/selectors/catalogue-selectors";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Field } from "@/components/ui/fields";
import { Input, Select } from "@/components/ui/input";
import { TechnicalDetailsDisclosure } from "@/components/ui/technical-details";
import { PageHeader } from "@/components/ui/page-header";
import { PaginationBar } from "@/components/ui/pagination";
import { StatusBadge } from "@/components/ui/status-badge";
import { DataTable, Td } from "@/components/ui/table";
import { EmptyState, ErrorState, LoadingState, Notice, SuccessBanner } from "@/components/ui/states";
import { MotionPage } from "@/components/ui/motion-page";
import { usePage } from "@/hooks/usePage";
import { useSearchSelection } from "@/hooks/useSearchSelection";
import { api } from "@/lib/api/endpoints";
import { formatApiError } from "@/lib/api/errors";
import { isUuid } from "@/lib/ids";
import { queryKeys } from "@/lib/query-keys";
import { useToast } from "@/components/ui/toast-context";

const STAGES = [
  "ingestion_and_validation",
  "canonical_processing",
  "comparison_unit_preparation",
  "matching_evaluation",
  "run_completion",
];

const OUTCOMES = ["processed", "rejected", "not_applicable", "limited_not_executed"];

export function TechnicalPage() {
  const queryClient = useQueryClient();
  const { push } = useToast();
  const stagePage = usePage();
  const conditionPage = usePage();
  const [matchingRunId, setMatchingRunId] = useSearchSelection("run");
  const [stageOutcomeId, setStageOutcomeId] = useState("");
  const [conditionId, setConditionId] = useState("");
  const [stageName, setStageName] = useState("");
  const [scopeKind, setScopeKind] = useState("");
  const [confirm, setConfirm] = useState<"stage" | "condition" | null>(null);
  const [stageForm, setStageForm] = useState({
    matching_run_id: "",
    stage_name: STAGES[0],
    subject_kind: "reconciliation_run",
    subject_id: "",
    processing_outcome: "processed",
    reason_code: "",
    unresolved_marker: "",
  });
  const [conditionForm, setConditionForm] = useState({
    matching_run_id: "",
    subject_kind: "reconciliation_run",
    subject_id: "",
    condition_code: "",
    unresolved_marker: "",
  });

  const stageFilters = {
    matching_run_id: isUuid(matchingRunId) ? matchingRunId : undefined,
    stage_name: stageName || undefined,
    limit: stagePage.limit,
    offset: stagePage.offset,
  };
  const conditionFilters = {
    matching_run_id: isUuid(matchingRunId) ? matchingRunId : undefined,
    scope_kind: scopeKind || undefined,
    limit: conditionPage.limit,
    offset: conditionPage.offset,
  };
  const stages = useQuery({
    queryKey: queryKeys.stageOutcomes(stageFilters),
    queryFn: ({ signal }) => api.listStageOutcomes(stageFilters, signal),
  });
  const conditions = useQuery({
    queryKey: queryKeys.technicalConditions(conditionFilters),
    queryFn: ({ signal }) => api.listTechnicalConditions(conditionFilters, signal),
  });
  const stageDetail = useQuery({
    queryKey: ["stage-outcomes", stageOutcomeId],
    queryFn: ({ signal }) => api.getStageOutcome(stageOutcomeId, signal),
    enabled: isUuid(stageOutcomeId),
  });
  const conditionDetail = useQuery({
    queryKey: ["technical-conditions", conditionId],
    queryFn: ({ signal }) => api.getTechnicalCondition(conditionId, signal),
    enabled: isUuid(conditionId),
  });
  const recordStage = useMutation({
    mutationFn: () =>
      api.recordStageOutcome({
        matching_run_id: stageForm.matching_run_id,
        stage_name: stageForm.stage_name,
        subject_kind: stageForm.subject_kind,
        subject_id: stageForm.subject_id,
        processing_outcome: stageForm.processing_outcome,
        reason_code: stageForm.reason_code || null,
        unresolved_marker: stageForm.unresolved_marker || null,
      }),
    onSuccess: async () => {
      push("Stage outcome recorded.");
      await queryClient.invalidateQueries({ queryKey: ["stage-outcomes"] });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });
  const recordCondition = useMutation({
    mutationFn: () =>
      api.recordTechnicalCondition({
        matching_run_id: conditionForm.matching_run_id,
        subject_kind: conditionForm.subject_kind,
        subject_id: conditionForm.subject_id,
        condition_code: conditionForm.condition_code || null,
        unresolved_marker: conditionForm.unresolved_marker || null,
      }),
    onSuccess: async () => {
      push("Technical condition recorded.");
      await queryClient.invalidateQueries({ queryKey: ["technical-conditions"] });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });

  return (
    <MotionPage className="grid min-w-0 gap-4">
      <PageHeader
        kicker="Pipeline records"
        title="Technical processing"
        description="Inspect and explicitly record stage outcomes and technical conditions. Matching execution does not write these records automatically."
        crumbs={[{ label: "Overview", to: "/" }, { label: "Technical processing" }]}
      />
      <Notice>
        Processing outcomes stay separate from matching dispositions and financial conditions.
        Recording is explicit and uses the existing API contracts.
      </Notice>

      <Card title="Filters">
        <div className="grid gap-3 md:grid-cols-3">
          <RunSelector
            id="tech-run-selector"
            label="Filter by matching run"
            value={matchingRunId}
            onChange={(id) => {
              setMatchingRunId(id);
              stagePage.reset();
              conditionPage.reset();
            }}
          />
          <Field label="Stage name" htmlFor="tech_stage">
            <Select id="tech_stage" value={stageName} onChange={(event) => setStageName(event.target.value)}>
              <option value="">All stages</option>
              {STAGES.map((stage) => (
                <option key={stage} value={stage}>
                  {stage}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Scope kind" htmlFor="tech_scope">
            <Input id="tech_scope" value={scopeKind} onChange={(event) => setScopeKind(event.target.value)} />
          </Field>
        </div>
      </Card>

      <Card title="Stage outcomes">
        {stages.isLoading ? <LoadingState /> : null}
        {stages.isError ? <ErrorState message={formatApiError(stages.error)} /> : null}
        {stages.data?.items.length === 0 ? <EmptyState title="No stage outcomes match these filters" /> : null}
        {stages.data && stages.data.items.length > 0 ? (
          <>
            <DataTable headers={["Stage", "Outcome", "Subject", "Reason"]}>
              {stages.data.items.map((item) => (
                <tr
                  key={item.stage_outcome_id}
                  className="cursor-pointer"
                  onClick={() => setStageOutcomeId(item.stage_outcome_id)}
                >
                  <Td>{item.stage_name}</Td>
                  <Td>
                    <StatusBadge value={item.processing_outcome} />
                  </Td>
                  <Td mono>{item.subject_target_id}</Td>
                  <Td>{item.reason_code ?? item.unresolved_marker ?? "—"}</Td>
                </tr>
              ))}
            </DataTable>
            <PaginationBar
              pagination={stages.data.pagination}
              onPrevious={stagePage.previous}
              onNext={() => stagePage.next(stages.data.pagination.total)}
            />
          </>
        ) : null}
        {stageDetail.isError ? <ErrorState message={formatApiError(stageDetail.error)} /> : null}
        {stageDetail.data ? (
          <dl className="mt-3 grid gap-2 text-sm">
            <p className="font-medium">Selected stage outcome</p>
            <p>Stage: {stageDetail.data.stage_name}</p>
            <p>Outcome: {stageDetail.data.processing_outcome}</p>
            <p>Reason: {stageDetail.data.reason_code ?? stageDetail.data.unresolved_marker ?? "—"}</p>
          </dl>
        ) : null}
      </Card>

      <Card title="Technical conditions">
        {conditions.isLoading ? <LoadingState /> : null}
        {conditions.isError ? <ErrorState message={formatApiError(conditions.error)} /> : null}
        {conditions.data?.items.length === 0 ? (
          <EmptyState title="No technical conditions match these filters" />
        ) : null}
        {conditions.data && conditions.data.items.length > 0 ? (
          <>
            <DataTable headers={["Scope", "Subject", "Code", "Unresolved"]}>
              {conditions.data.items.map((item) => (
                <tr
                  key={item.condition_id}
                  className="cursor-pointer"
                  onClick={() => setConditionId(item.condition_id)}
                >
                  <Td>{item.scope_kind}</Td>
                  <Td mono>{item.subject_target_id}</Td>
                  <Td>{item.condition_code ?? "—"}</Td>
                  <Td>{item.unresolved_marker ?? "—"}</Td>
                </tr>
              ))}
            </DataTable>
            <PaginationBar
              pagination={conditions.data.pagination}
              onPrevious={conditionPage.previous}
              onNext={() => conditionPage.next(conditions.data.pagination.total)}
            />
          </>
        ) : null}
        {conditionDetail.isError ? <ErrorState message={formatApiError(conditionDetail.error)} /> : null}
        {conditionDetail.data ? (
          <dl className="mt-3 grid gap-2 text-sm">
            <p className="font-medium">Selected technical condition</p>
            <p>Scope: {conditionDetail.data.scope_kind}</p>
            <p>Code: {conditionDetail.data.condition_code ?? "—"}</p>
            <p>Unresolved: {conditionDetail.data.unresolved_marker ?? "—"}</p>
          </dl>
        ) : null}
      </Card>

      <Card title="Record a stage outcome">
        <div className="grid gap-3 md:grid-cols-2">
          <RunSelector
            id="stage-run-selector"
            label="Matching run"
            value={stageForm.matching_run_id}
            onChange={(id) => setStageForm({ ...stageForm, matching_run_id: id })}
          />
          <TechnicalDetailsDisclosure title="Subject identifier">
            <Field label="Subject ID" htmlFor="stage_subject">
              <Input
                id="stage_subject"
                value={stageForm.subject_id}
                onChange={(event) => setStageForm({ ...stageForm, subject_id: event.target.value })}
              />
            </Field>
          </TechnicalDetailsDisclosure>
          <Field label="Stage" htmlFor="stage_name">
            <Select
              id="stage_name"
              value={stageForm.stage_name}
              onChange={(event) => setStageForm({ ...stageForm, stage_name: event.target.value })}
            >
              {STAGES.map((stage) => (
                <option key={stage} value={stage}>
                  {stage}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Processing outcome" htmlFor="processing_outcome">
            <Select
              id="processing_outcome"
              value={stageForm.processing_outcome}
              onChange={(event) => setStageForm({ ...stageForm, processing_outcome: event.target.value })}
            >
              {OUTCOMES.map((outcome) => (
                <option key={outcome} value={outcome}>
                  {outcome}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Subject kind" htmlFor="stage_kind">
            <Input
              id="stage_kind"
              value={stageForm.subject_kind}
              onChange={(event) => setStageForm({ ...stageForm, subject_kind: event.target.value })}
            />
          </Field>
          <Field label="Reason code" htmlFor="reason_code">
            <Input
              id="reason_code"
              value={stageForm.reason_code}
              onChange={(event) => setStageForm({ ...stageForm, reason_code: event.target.value })}
            />
          </Field>
        </div>
        <Button className="mt-3" onClick={() => setConfirm("stage")}>
          Record stage outcome
        </Button>
        {recordStage.isError ? <ErrorState message={formatApiError(recordStage.error)} /> : null}
        {recordStage.data ? <SuccessBanner>Stage outcome recorded.</SuccessBanner> : null}
      </Card>

      <Card title="Record a technical condition">
        <div className="grid gap-3 md:grid-cols-2">
          <RunSelector
            id="condition-run-selector"
            label="Matching run"
            value={conditionForm.matching_run_id}
            onChange={(id) => setConditionForm({ ...conditionForm, matching_run_id: id })}
          />
          <TechnicalDetailsDisclosure title="Subject identifier">
            <Field label="Subject ID" htmlFor="cond_subject">
              <Input
                id="cond_subject"
                value={conditionForm.subject_id}
                onChange={(event) => setConditionForm({ ...conditionForm, subject_id: event.target.value })}
              />
            </Field>
          </TechnicalDetailsDisclosure>
          <Field label="Subject kind" htmlFor="cond_kind">
            <Input
              id="cond_kind"
              value={conditionForm.subject_kind}
              onChange={(event) => setConditionForm({ ...conditionForm, subject_kind: event.target.value })}
            />
          </Field>
          <Field label="Condition code" htmlFor="condition_code">
            <Input
              id="condition_code"
              value={conditionForm.condition_code}
              onChange={(event) =>
                setConditionForm({ ...conditionForm, condition_code: event.target.value })
              }
            />
          </Field>
        </div>
        <Button className="mt-3" onClick={() => setConfirm("condition")}>
          Record technical condition
        </Button>
        {recordCondition.isError ? <ErrorState message={formatApiError(recordCondition.error)} /> : null}
        {recordCondition.data ? <SuccessBanner>Technical condition recorded.</SuccessBanner> : null}
      </Card>

      <ConfirmDialog
        open={confirm === "stage"}
        title="Record this stage outcome?"
        description="This writes an explicit technical processing record. It does not change matching dispositions."
        confirmLabel="Record"
        pending={recordStage.isPending}
        onCancel={() => setConfirm(null)}
        onConfirm={() => recordStage.mutate(undefined, { onSettled: () => setConfirm(null) })}
      />
      <ConfirmDialog
        open={confirm === "condition"}
        title="Record this technical condition?"
        description="A technical condition requires exactly one of condition code or unresolved marker."
        confirmLabel="Record"
        pending={recordCondition.isPending}
        onCancel={() => setConfirm(null)}
        onConfirm={() => recordCondition.mutate(undefined, { onSettled: () => setConfirm(null) })}
      />
    </MotionPage>
  );
}
