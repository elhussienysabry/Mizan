import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";
import { z } from "zod";
import { ProvenanceBadge } from "@/components/finance/ProvenanceBadge";
import {
  CanonicalizationRunSelector,
  IngestionRunSelector,
  RuleVersionSelector,
  RunSelector,
  ScopeSelector,
} from "@/components/selectors/catalogue-selectors";
import { StatusTimeline } from "@/components/ui/activity-timeline";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Field, KeyValue } from "@/components/ui/fields";
import { Input, Textarea } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { StatusBadge } from "@/components/ui/status-badge";
import { TechnicalDetailsDisclosure } from "@/components/ui/technical-details";
import { WorkflowStepper } from "@/components/ui/workflow-stepper";
import { EmptyState, ErrorState, LoadingState, Notice, SuccessBanner } from "@/components/ui/states";
import { MotionPage } from "@/components/ui/motion-page";
import { useToast } from "@/components/ui/toast-context";
import { motion } from "motion/react";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { useSearchSelection } from "@/hooks/useSearchSelection";
import { motionTiming, transitionFor } from "@/lib/motion";
import { api } from "@/lib/api/endpoints";
import { formatApiError } from "@/lib/api/errors";
import {
  BOUNDARIES,
  SOURCE_CATEGORIES,
  type ComparisonUnitCreate,
  type IngestionRunListItem,
  type MatchingRuleVersionListItem,
} from "@/lib/api/types";
import { isUuid } from "@/lib/ids";
import { boundaryLabel, formatWhen, statusLabel } from "@/lib/labels";
import { isMatchingRunOpen } from "@/lib/lifecycle";
import { queryKeys } from "@/lib/query-keys";
import { rememberId } from "@/lib/recent-ids";

const ruleSchema = z.object({
  version_label: z.string().trim().min(1, "Enter a rule name."),
  provisional_label: z.string().optional(),
  scope_id: z.string().trim().min(1, "Enter a scope name."),
  gateway_id: z.string().trim().min(1, "Enter a gateway name."),
  bank_account_reference: z.string().trim().min(1, "Enter a bank account label."),
  orders_file: z.string().trim().min(1, "Enter the Orders file name."),
  payments_file: z.string().trim().min(1, "Enter the Payment Transactions file name."),
  settlements_file: z.string().optional(),
  settlement_lines_file: z.string().optional(),
});

export function MatchingRunsPage() {
  const queryClient = useQueryClient();
  const { push } = useToast();
  const reduced = usePrefersReducedMotion();
  const [runId, setRunId] = useSearchSelection("run");
  const [confirm, setConfirm] = useState<"execute" | "finalize" | "start" | null>(null);
  const [unitsJson, setUnitsJson] = useState("[]");
  const [packetOutcomeId, setPacketOutcomeId] = useState("");
  const [ingestion, setIngestion] = useState<IngestionRunListItem | undefined>();
  const [canonicalizationId, setCanonicalizationId] = useState("");
  const [ruleId, setRuleId] = useState("");
  const [rule, setRule] = useState<MatchingRuleVersionListItem | undefined>();
  const [scopeId, setScopeId] = useState("");
  const [ordersBoundary, setOrdersBoundary] = useState(true);
  const [paymentsBoundary, setPaymentsBoundary] = useState(true);
  const [startError, setStartError] = useState("");

  const ruleForm = useForm<z.infer<typeof ruleSchema>>({
    resolver: zodResolver(ruleSchema),
    defaultValues: {
      version_label: "",
      provisional_label: "",
      scope_id: "",
      gateway_id: "",
      bank_account_reference: "",
      orders_file: "orders.csv",
      payments_file: "payments.csv",
      settlements_file: "gateway_settlements.csv",
      settlement_lines_file: "gateway_settlement_lines.csv",
    },
  });

  const register = useMutation({
    mutationFn: api.registerRuleVersion,
    onSuccess: async () => {
      push("Matching rule version stored.");
      await queryClient.invalidateQueries({ queryKey: ["matching", "rules"] });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });
  const start = useMutation({
    mutationFn: api.createMatchingRun,
    onSuccess: async (result) => {
      rememberId("matching", result.matching_run_id);
      setRunId(result.matching_run_id);
      push("Matching run created.");
      await queryClient.invalidateQueries({ queryKey: ["matching"] });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });
  const runQuery = useQuery({
    queryKey: queryKeys.matchingRun(runId),
    queryFn: ({ signal }) => api.getMatchingRun(runId, signal),
    enabled: isUuid(runId),
  });
  const execute = useMutation({
    mutationFn: ({ id, finalize }: { id: string; finalize: boolean }) =>
      api.executeMatchingRun(id, finalize),
    onSuccess: async () => {
      push("Matching execution finished. The run remains open until you finalize it.");
      await queryClient.invalidateQueries({ queryKey: ["matching"] });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });
  const finalize = useMutation({
    mutationFn: (id: string) => api.finalizeMatchingRun(id),
    onSuccess: async () => {
      push("Matching run finalized.");
      await queryClient.invalidateQueries({ queryKey: ["matching"] });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });
  const recordUnits = useMutation({
    mutationFn: () => {
      let units: unknown;
      try {
        units = JSON.parse(unitsJson) as unknown;
      } catch {
        throw new Error("Comparison units must be valid JSON.");
      }
      if (!Array.isArray(units)) {
        throw new Error("Comparison units must be valid JSON.");
      }
      return api.recordComparisonUnits(runId, units as ComparisonUnitCreate[]);
    },
    onSuccess: async () => {
      push("Comparison units recorded.");
      await queryClient.invalidateQueries({ queryKey: ["matching"] });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });
  const recordPacket = useMutation({
    mutationFn: () =>
      api.recordEvidencePacket(runId, { boundary_outcome_id: packetOutcomeId, references: [], markers: [] }),
    onSuccess: async () => {
      push("Evidence packet recorded.");
      await queryClient.invalidateQueries({ queryKey: ["matching"] });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });

  const open = runQuery.data
    ? isMatchingRunOpen(runQuery.data.run_status, runQuery.data.finalized_at)
    : false;
  const outcomesQuery = useQuery({
    queryKey: queryKeys.matchingOutcomes(runId, 0),
    queryFn: ({ signal }) => api.listOutcomes(runId, { limit: 50, offset: 0 }, signal),
    enabled: isUuid(runId),
  });
  const canonicalizationOptions = useQuery({
    queryKey: ["canonicalization", "catalogue", ingestion?.run_id ?? "", ""],
    queryFn: ({ signal }) =>
      api.listCanonicalizationRuns(
        { ingestion_run_id: ingestion?.run_id, limit: 50, offset: 0 },
        signal,
      ),
    enabled: Boolean(ingestion?.run_id),
  });
  const autoCanonicalizationId =
    !canonicalizationId && (canonicalizationOptions.data?.items.length ?? 0) === 1
      ? canonicalizationOptions.data?.items[0]?.canonicalization_run_id ?? ""
      : "";
  const selectedCanonicalizationId = canonicalizationId || autoCanonicalizationId;
  const createStep = !ruleId ? 0 : !ingestion ? 1 : !selectedCanonicalizationId ? 2 : 3;

  const requestStart = () => {
    if (!ingestion || !selectedCanonicalizationId || !ruleId) {
      setStartError("Select a finalized ingestion run, its canonicalization run, and a rule version.");
      return;
    }
    if (!ordersBoundary && !paymentsBoundary) {
      setStartError("Select at least one supported boundary.");
      return;
    }
    setStartError("");
    setConfirm("start");
  };

  return (
    <MotionPage className="grid min-w-0 gap-4">
      <PageHeader
        kicker="Reconciliation"
        title="Matching runs"
        description="Select stored rules and batches, review the configuration, then create and execute the run."
        crumbs={[{ label: "Overview", to: "/" }, { label: "Matching runs" }]}
      />
      <Notice>
        Gateway settlements to bank transactions remains deferred and cannot be started. The
        application resolves internal identifiers after you select readable records.
      </Notice>

      <Card title="Register reconciliation rules">
        <form
          className="grid gap-3 md:grid-cols-2"
          onSubmit={ruleForm.handleSubmit((values) => {
            const source_files: Array<{ supplied_file_name: string; source_category: string }> = [
              { supplied_file_name: values.orders_file, source_category: SOURCE_CATEGORIES[0] },
              { supplied_file_name: values.payments_file, source_category: SOURCE_CATEGORIES[1] },
            ];
            if (values.settlements_file?.trim()) {
              source_files.push({
                supplied_file_name: values.settlements_file.trim(),
                source_category: SOURCE_CATEGORIES[2],
              });
            }
            if (values.settlement_lines_file?.trim()) {
              source_files.push({
                supplied_file_name: values.settlement_lines_file.trim(),
                source_category: SOURCE_CATEGORIES[2],
              });
            }
            register.mutate({
              version_label: values.version_label,
              provisional_label: values.provisional_label?.trim() || null,
              scopes: [
                {
                  scope_id: values.scope_id,
                  gateway_id: values.gateway_id,
                  bank_account_reference: values.bank_account_reference,
                  source_files,
                },
              ],
            });
          })}
        >
          <Field label="Rule name" htmlFor="version_label" error={ruleForm.formState.errors.version_label?.message}>
            <Input id="version_label" {...ruleForm.register("version_label")} />
          </Field>
          <Field label="Optional description" htmlFor="provisional_label">
            <Input id="provisional_label" {...ruleForm.register("provisional_label")} />
          </Field>
          <Field label="Scope name" htmlFor="scope_id" error={ruleForm.formState.errors.scope_id?.message}>
            <Input id="scope_id" {...ruleForm.register("scope_id")} />
          </Field>
          <Field label="Gateway name" htmlFor="gateway_id" error={ruleForm.formState.errors.gateway_id?.message}>
            <Input id="gateway_id" {...ruleForm.register("gateway_id")} />
          </Field>
          <Field
            label="Bank account label"
            htmlFor="bank_account_reference"
            error={ruleForm.formState.errors.bank_account_reference?.message}
          >
            <Input id="bank_account_reference" {...ruleForm.register("bank_account_reference")} />
          </Field>
          <Field label="Orders file name" htmlFor="orders_file" error={ruleForm.formState.errors.orders_file?.message}>
            <Input id="orders_file" {...ruleForm.register("orders_file")} />
          </Field>
          <Field
            label="Payment Transactions file name"
            htmlFor="payments_file"
            error={ruleForm.formState.errors.payments_file?.message}
          >
            <Input id="payments_file" {...ruleForm.register("payments_file")} />
          </Field>
          <Field label="Gateway Settlements file name" htmlFor="settlements_file">
            <Input id="settlements_file" {...ruleForm.register("settlements_file")} />
          </Field>
          <Field label="Gateway Settlement lines file name" htmlFor="settlement_lines_file">
            <Input id="settlement_lines_file" {...ruleForm.register("settlement_lines_file")} />
          </Field>
          <div>
            <Button type="submit" loading={register.isPending}>
              Register rule version
            </Button>
          </div>
        </form>
        {register.isError ? <ErrorState message={formatApiError(register.error)} /> : null}
        {register.data ? (
          <SuccessBanner>
            Rule {register.data.version_label}
            {register.data.reused_existing ? " reused an existing configuration." : " registered."}
          </SuccessBanner>
        ) : null}
      </Card>

      <Card title="Create a matching run">
        <WorkflowStepper
          steps={["Select rules", "Select batch", "Select canonicalization", "Review and create"]}
          current={createStep}
        />
        <div className="mt-4 grid gap-3">
          <RuleVersionSelector
            value={ruleId}
            onChange={(id, next) => {
              setRuleId(id);
              setRule(next);
              setScopeId(next?.scopes[0]?.scope_id ?? "");
            }}
          />
          {rule ? (
            <ScopeSelector scopes={rule.scopes} value={scopeId} onChange={setScopeId} />
          ) : null}
          <IngestionRunSelector
            status="finalized"
            label="Select finalized ingestion batch"
            value={ingestion?.run_id ?? ""}
            onChange={(_id, next) => {
              setIngestion(next);
              setCanonicalizationId("");
            }}
          />
          <CanonicalizationRunSelector
            ingestionRunId={ingestion?.run_id ?? ""}
            value={selectedCanonicalizationId}
            onChange={(id) => setCanonicalizationId(id)}
          />
          <fieldset className="grid gap-2">
            <legend className="text-sm font-medium">Boundaries</legend>
            {BOUNDARIES.map((boundary) => (
              <label key={boundary.value} className="flex items-center gap-2 text-sm">
                {boundary.deferred ? (
                  <input type="checkbox" disabled />
                ) : (
                  <input
                    type="checkbox"
                    checked={
                      boundary.value === "orders_to_payments" ? ordersBoundary : paymentsBoundary
                    }
                    onChange={(event) => {
                      if (boundary.value === "orders_to_payments") {
                        setOrdersBoundary(event.target.checked);
                      } else {
                        setPaymentsBoundary(event.target.checked);
                      }
                    }}
                  />
                )}
                {boundary.label}
                {boundary.deferred ? " (deferred; API rejects start)" : null}
              </label>
            ))}
          </fieldset>
          {ingestion && rule ? (
            <div className="rounded-[2px] border border-line bg-surface p-3 text-sm">
              <p className="font-medium">Review</p>
              <p>Rules: {rule.version_label}</p>
              <p>Batch: {ingestion.snapshot_reference || "Untitled ingestion batch"}</p>
              <p>Scope: {scopeId || "first declared scope"}</p>
            </div>
          ) : null}
          {startError ? (
            <motion.p
              role="alert"
              className="text-sm text-danger"
              initial={reduced ? false : { opacity: 0, y: -4 }}
              animate={{ opacity: 1, y: 0 }}
              transition={transitionFor(reduced, motionTiming.short)}
            >
              {startError}
            </motion.p>
          ) : null}
          <Button type="button" loading={start.isPending} onClick={requestStart}>
            Create run
          </Button>
        </div>
        {start.isError ? <ErrorState message={formatApiError(start.error)} /> : null}
        {start.data ? (
          <SuccessBanner>
            Matching run started as {statusLabel(start.data.run_status)} using {start.data.rule_version_label}.
          </SuccessBanner>
        ) : null}
      </Card>

      <Card title="Execute and follow a run">
        <RunSelector
          value={runId}
          onChange={(id) => {
            setRunId(id);
            if (id) rememberId("matching", id);
          }}
        />
        {runQuery.isLoading ? <LoadingState label="Loading matching run" /> : null}
        {runQuery.isError ? <ErrorState message={formatApiError(runQuery.error)} /> : null}
        {!runId ? <EmptyState title="Select a matching run to inspect its lifecycle" /> : null}
        {runQuery.data ? (
          <div className="mt-4 grid gap-4">
            <StatusTimeline
              steps={[
                { label: "Started", value: formatWhen(runQuery.data.started_at), done: true },
                {
                  label: "Current status",
                  value: statusLabel(runQuery.data.run_status),
                  done: runQuery.data.run_status !== "RUNNING",
                },
                {
                  label: "Finalized",
                  value: runQuery.data.finalized_at ? formatWhen(runQuery.data.finalized_at) : "Not finalized",
                  done: Boolean(runQuery.data.finalized_at),
                },
              ]}
            />
            {runQuery.data.open_run_notice ? <Notice>{runQuery.data.open_run_notice}</Notice> : null}
            <dl className="grid gap-3 md:grid-cols-3">
              <KeyValue label="Status" value={<StatusBadge value={runQuery.data.run_status} />} />
              <KeyValue label="Rule version" value={runQuery.data.rule_version_label} />
              <KeyValue
                label="Boundaries"
                value={runQuery.data.declared_boundaries.map(boundaryLabel).join(", ")}
              />
              <KeyValue label="Engine-evaluated outcomes" value={String(runQuery.data.engine_evaluated_outcome_count)} />
              <KeyValue label="Caller-declared outcomes" value={String(runQuery.data.caller_declared_outcome_count)} />
              <KeyValue
                label="Confirmed matches"
                value={`${runQuery.data.confirmed_match_count} (engine-evaluated only)`}
              />
            </dl>
            <div className="flex flex-wrap gap-2">
              <Button disabled={!open} onClick={() => setConfirm("execute")}>
                Execute matching
              </Button>
              <Button variant="secondary" disabled={!open} onClick={() => setConfirm("finalize")}>
                Finalize without execute
              </Button>
              <Link className="inline-flex h-9 items-center text-sm text-accent underline" to={`/results?run=${runQuery.data.matching_run_id}`}>
                Open results
              </Link>
            </div>
            {!open ? (
              <p className="text-sm text-muted">
                Execute and finalize are available only while the run status is RUNNING and the run
                is not finalized.
              </p>
            ) : null}
            {execute.data ? (
              <SuccessBanner>
                Execute completed with status {execute.data.run_status}.
                {open
                  ? " The run remains open so stored outcomes and evidence packets can be inspected before finalization."
                  : ""}
              </SuccessBanner>
            ) : null}
            {finalize.data ? <SuccessBanner>Finalize completed with status {finalize.data.run_status}.</SuccessBanner> : null}
            {execute.isError ? <ErrorState message={formatApiError(execute.error)} /> : null}
            {finalize.isError ? <ErrorState message={formatApiError(finalize.error)} /> : null}
            {outcomesQuery.isError ? <ErrorState message={formatApiError(outcomesQuery.error)} /> : null}
            {outcomesQuery.data?.items && outcomesQuery.data.items.length > 0 ? (
              <div className="grid gap-2">
                <p className="text-sm font-medium">Recorded outcomes</p>
                <p className="text-sm text-ink-soft">
                  Engine-evaluated and caller-declared outcomes stay separate. Select an outcome to
                  record an evidence packet while the run is open.
                </p>
                <ul className="grid gap-2">
                  {outcomesQuery.data.items.map((item) => (
                    <li key={item.boundary_outcome_id}>
                      <button
                        type="button"
                        className="w-full rounded-[2px] border border-line bg-surface px-3 py-2 text-left text-sm"
                        onClick={() => setPacketOutcomeId(item.boundary_outcome_id)}
                      >
                        <span className="flex flex-wrap items-center gap-2">
                          <span>{item.disposition}</span>
                          <ProvenanceBadge value={item.disposition_provenance} />
                          <span>{item.evidence_packet_id ? "Packet recorded" : "No packet"}</span>
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
            {outcomesQuery.data?.items?.length === 0 ? (
              <p className="text-sm text-muted">No boundary outcomes are stored for this run yet.</p>
            ) : null}
            <TechnicalDetailsDisclosure
              copyValue={[
                runQuery.data.matching_run_id,
                runQuery.data.snapshot_id,
                runQuery.data.ingestion_run_id,
                runQuery.data.canonicalization_run_id,
                runQuery.data.rule_version_id,
              ].join("\n")}
            >
              <p>Matching run: {runQuery.data.matching_run_id}</p>
              <p>Snapshot: {runQuery.data.snapshot_id}</p>
              <p>Ingestion: {runQuery.data.ingestion_run_id}</p>
              <p>Canonicalization: {runQuery.data.canonicalization_run_id}</p>
              <p>Rule version: {runQuery.data.rule_version_id}</p>
            </TechnicalDetailsDisclosure>
          </div>
        ) : null}
      </Card>

      <Card title="Advanced recording">
        <Notice>
          Engine execution already records comparison units, outcomes, and evidence packets for
          validated matching rules. Additional packet recording is available only when the
          application contract still allows it. Inspect stored packets on the Results screen.
        </Notice>
        <TechnicalDetailsDisclosure title="Record declared comparison units or an evidence packet">
          <Field label="Units JSON" htmlFor="units_json">
            <Textarea id="units_json" value={unitsJson} onChange={(event) => setUnitsJson(event.target.value)} />
          </Field>
          <Button className="mt-3" disabled={!open} loading={recordUnits.isPending} onClick={() => recordUnits.mutate()}>
            Record comparison units
          </Button>
          {recordUnits.isError ? <ErrorState message={formatApiError(recordUnits.error)} /> : null}
          {recordUnits.data ? <SuccessBanner>Comparison units recorded.</SuccessBanner> : null}
          <Field label="Selected boundary outcome" htmlFor="packet_outcome">
            <Input
              id="packet_outcome"
              value={packetOutcomeId}
              onChange={(event) => setPacketOutcomeId(event.target.value)}
              placeholder="Select an outcome above, or paste its identifier"
            />
          </Field>
          <Button
            className="mt-3"
            disabled={!isUuid(runId) || !isUuid(packetOutcomeId) || recordPacket.isPending}
            onClick={() => recordPacket.mutate()}
          >
            Record evidence packet
          </Button>
          {recordPacket.isError ? <ErrorState message={formatApiError(recordPacket.error)} /> : null}
        </TechnicalDetailsDisclosure>
      </Card>

      <ConfirmDialog
        open={confirm === "start"}
        title="Create this matching run?"
        description={`Rules ${rule?.version_label ?? ""} will evaluate ${ingestion?.snapshot_reference || "the selected batch"}.`}
        confirmLabel="Create run"
        pending={start.isPending}
        onCancel={() => setConfirm(null)}
        onConfirm={() => {
          if (!ingestion || !selectedCanonicalizationId || !ruleId) {
            setConfirm(null);
            return;
          }
          start.mutate(
            {
              snapshot_id: ingestion.snapshot_id,
              ingestion_run_id: ingestion.run_id,
              canonicalization_run_id: selectedCanonicalizationId,
              rule_version_id: ruleId,
              boundaries: [
                ordersBoundary ? "orders_to_payments" : null,
                paymentsBoundary ? "payments_to_gateway_settlements" : null,
              ].filter((item): item is string => Boolean(item)),
            },
            { onSettled: () => setConfirm(null) },
          );
        }}
      />
      <ConfirmDialog
        open={confirm === "execute"}
        title="Execute matching evaluation?"
        description="This evaluates matching rules on the engine. The run stays open so stored outcomes and evidence packets can be inspected before finalization."
        confirmLabel="Execute"
        pending={execute.isPending}
        onCancel={() => setConfirm(null)}
        onConfirm={() => execute.mutate({ id: runId, finalize: false }, { onSettled: () => setConfirm(null) })}
      />
      <ConfirmDialog
        open={confirm === "finalize"}
        title="Finalize this matching run?"
        description="Finalization is irreversible through the current API. The run must already satisfy existing finalization rules."
        confirmLabel="Finalize"
        pending={finalize.isPending}
        onCancel={() => setConfirm(null)}
        onConfirm={() => finalize.mutate(runId, { onSettled: () => setConfirm(null) })}
      />
    </MotionPage>
  );
}