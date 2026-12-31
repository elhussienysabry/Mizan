import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Field, KeyValue } from "@/components/ui/fields";
import { Input, Textarea } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { StatusBadge } from "@/components/ui/status-badge";
import { EmptyState, ErrorState, LoadingState, Notice, SuccessBanner } from "@/components/ui/states";
import { api } from "@/lib/api/endpoints";
import { formatApiError } from "@/lib/api/errors";
import { BOUNDARIES, SOURCE_CATEGORIES, type ComparisonUnitCreate } from "@/lib/api/types";
import { isUuid } from "@/lib/ids";
import { isMatchingRunOpen } from "@/lib/lifecycle";
import { queryKeys } from "@/lib/query-keys";
import { rememberId } from "@/lib/recent-ids";

const uuidField = z.string().refine(isUuid, "Enter a valid UUID.");

const ruleSchema = z.object({
  version_label: z.string().trim().min(1, "Enter a version label."),
  provisional_label: z.string().optional(),
  scope_id: z.string().trim().min(1, "Enter a scope ID."),
  gateway_id: z.string().trim().min(1, "Enter a gateway ID."),
  bank_account_reference: z.string().trim().min(1, "Enter a bank account reference."),
  orders_file: z.string().trim().min(1, "Enter the Orders file name."),
  payments_file: z.string().trim().min(1, "Enter the Payment Transactions file name."),
  settlements_file: z.string().optional(),
  settlement_lines_file: z.string().optional(),
});

const startSchema = z.object({
  snapshot_id: uuidField,
  ingestion_run_id: uuidField,
  canonicalization_run_id: uuidField,
  rule_version_id: uuidField,
  orders_to_payments: z.boolean(),
  payments_to_gateway_settlements: z.boolean(),
});

export function MatchingRunsPage() {
  const queryClient = useQueryClient();
  const [runId, setRunId] = useState("");
  const [confirm, setConfirm] = useState<"execute" | "finalize" | null>(null);
  const [unitsJson, setUnitsJson] = useState("[]");
  const [packetOutcomeId, setPacketOutcomeId] = useState("");

  const ruleForm = useForm<z.infer<typeof ruleSchema>>({
    resolver: zodResolver(ruleSchema),
    defaultValues: {
      version_label: "",
      provisional_label: "",
      scope_id: "",
      gateway_id: "",
      bank_account_reference: "",
      orders_file: "",
      payments_file: "",
      settlements_file: "",
      settlement_lines_file: "",
    },
  });
  const startForm = useForm<z.infer<typeof startSchema>>({
    resolver: zodResolver(startSchema),
    defaultValues: {
      snapshot_id: "",
      ingestion_run_id: "",
      canonicalization_run_id: "",
      rule_version_id: "",
      orders_to_payments: true,
      payments_to_gateway_settlements: true,
    },
  });

  const register = useMutation({ mutationFn: api.registerRuleVersion });
  const start = useMutation({
    mutationFn: api.createMatchingRun,
    onSuccess: (result) => {
      rememberId("matching", result.matching_run_id);
      setRunId(result.matching_run_id);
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
      await queryClient.invalidateQueries({ queryKey: queryKeys.matchingRun(runId) });
    },
  });
  const finalize = useMutation({
    mutationFn: (id: string) => api.finalizeMatchingRun(id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.matchingRun(runId) });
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
      await queryClient.invalidateQueries({ queryKey: queryKeys.matchingRun(runId) });
    },
  });
  const recordPacket = useMutation({
    mutationFn: () =>
      api.recordEvidencePacket(runId, { boundary_outcome_id: packetOutcomeId, references: [], markers: [] }),
  });

  const open = runQuery.data
    ? isMatchingRunOpen(runQuery.data.run_status, runQuery.data.finalized_at)
    : false;

  return (
    <div className="grid min-w-0 gap-4">
      <PageHeader
        kicker="Reconciliation"
        title="Matching runs"
        description="Register a matching rule version, start a run, then execute or finalize using the existing API lifecycle."
        crumbs={[{ label: "Overview", to: "/" }, { label: "Matching runs" }]}
      />
      <Notice>
        There is no API to list matching rule versions or matching runs. Keep the identifiers
        returned by these forms. Gateway Settlements ↔ Bank Transactions remains deferred and
        cannot be started.
      </Notice>

      <Card title="1. Register matching rule version">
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
          <Field label="Version label" htmlFor="version_label" error={ruleForm.formState.errors.version_label?.message}>
            <Input id="version_label" {...ruleForm.register("version_label")} />
          </Field>
          <Field label="Provisional label" htmlFor="provisional_label">
            <Input id="provisional_label" {...ruleForm.register("provisional_label")} />
          </Field>
          <Field label="Scope ID" htmlFor="scope_id" error={ruleForm.formState.errors.scope_id?.message}>
            <Input id="scope_id" {...ruleForm.register("scope_id")} />
          </Field>
          <Field label="Gateway ID" htmlFor="gateway_id" error={ruleForm.formState.errors.gateway_id?.message}>
            <Input id="gateway_id" {...ruleForm.register("gateway_id")} />
          </Field>
          <Field
            label="Bank account reference"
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
            <Button type="submit" disabled={register.isPending}>
              Register rule version
            </Button>
          </div>
        </form>
        {register.isError ? <ErrorState message={formatApiError(register.error)} /> : null}
        {register.data ? (
          <SuccessBanner>
            Rule version {register.data.rule_version_id} ({register.data.version_label})
            {register.data.reused_existing ? " reused an existing configuration." : " registered."}
          </SuccessBanner>
        ) : null}
      </Card>

      <Card title="2. Start matching run">
        <form
          className="grid gap-3 md:grid-cols-2"
          onSubmit={startForm.handleSubmit((values) => {
            const boundaries = [
              values.orders_to_payments ? "orders_to_payments" : null,
              values.payments_to_gateway_settlements ? "payments_to_gateway_settlements" : null,
            ].filter((item): item is string => Boolean(item));
            if (boundaries.length === 0) {
              startForm.setError("orders_to_payments", { message: "Select at least one supported boundary." });
              return;
            }
            start.mutate({
              snapshot_id: values.snapshot_id,
              ingestion_run_id: values.ingestion_run_id,
              canonicalization_run_id: values.canonicalization_run_id,
              rule_version_id: values.rule_version_id,
              boundaries,
            });
          })}
        >
          <Field label="Snapshot ID" htmlFor="snapshot_id" error={startForm.formState.errors.snapshot_id?.message}>
            <Input id="snapshot_id" {...startForm.register("snapshot_id")} />
          </Field>
          <Field
            label="Ingestion run ID"
            htmlFor="ingestion_run_id"
            error={startForm.formState.errors.ingestion_run_id?.message}
          >
            <Input id="ingestion_run_id" {...startForm.register("ingestion_run_id")} />
          </Field>
          <Field
            label="Canonicalization run ID"
            htmlFor="canonicalization_run_id"
            error={startForm.formState.errors.canonicalization_run_id?.message}
          >
            <Input id="canonicalization_run_id" {...startForm.register("canonicalization_run_id")} />
          </Field>
          <Field
            label="Rule version ID"
            htmlFor="start_rule_version_id"
            error={startForm.formState.errors.rule_version_id?.message}
          >
            <Input id="start_rule_version_id" {...startForm.register("rule_version_id")} />
          </Field>
          <fieldset className="md:col-span-2 grid gap-2">
            <legend className="text-sm font-medium">Boundaries</legend>
            {BOUNDARIES.map((boundary) => (
              <label key={boundary.value} className="flex items-center gap-2 text-sm">
                {boundary.deferred ? (
                  <input type="checkbox" disabled />
                ) : (
                  <input type="checkbox" {...startForm.register(boundary.value as "orders_to_payments" | "payments_to_gateway_settlements")} />
                )}
                {boundary.label}
                {boundary.deferred ? " (deferred; API rejects start)" : null}
              </label>
            ))}
            {startForm.formState.errors.orders_to_payments?.message ? (
              <p className="text-xs text-danger">{startForm.formState.errors.orders_to_payments.message}</p>
            ) : null}
          </fieldset>
          <div>
            <Button type="submit" disabled={start.isPending}>
              Start run
            </Button>
          </div>
        </form>
        {start.isError ? <ErrorState message={formatApiError(start.error)} /> : null}
        {start.data ? (
          <SuccessBanner>Matching run {start.data.matching_run_id} started with status {start.data.run_status}.</SuccessBanner>
        ) : null}
      </Card>

      <Card title="3. Inspect and advance a run">
        <form
          className="grid gap-3 md:grid-cols-[1fr_auto]"
          onSubmit={(event) => {
            event.preventDefault();
            const value = (event.currentTarget.elements.namedItem("lookup_run") as HTMLInputElement).value;
            setRunId(value.trim());
            rememberId("matching", value.trim());
          }}
        >
          <Field label="Matching run ID" htmlFor="lookup_run">
            <Input id="lookup_run" name="lookup_run" defaultValue={runId} />
          </Field>
          <div className="self-end">
            <Button type="submit">Load run</Button>
          </div>
        </form>
        {runQuery.isLoading ? <LoadingState label="Loading matching run" /> : null}
        {runQuery.isError ? <ErrorState message={formatApiError(runQuery.error)} /> : null}
        {!runQuery.data && isUuid(runId) === false && runId ? (
          <EmptyState title="Enter a valid matching run UUID" />
        ) : null}
        {runQuery.data ? (
          <div className="mt-4 grid gap-4">
            <dl className="grid gap-3 md:grid-cols-3">
              <KeyValue label="Status" value={<StatusBadge value={runQuery.data.run_status} />} />
              <KeyValue label="Rule version" value={runQuery.data.rule_version_label} />
              <KeyValue label="Boundaries" value={runQuery.data.declared_boundaries.join(", ")} />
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
            {execute.data ? <SuccessBanner>Execute completed with status {execute.data.run_status}.</SuccessBanner> : null}
            {finalize.data ? <SuccessBanner>Finalize completed with status {finalize.data.run_status}.</SuccessBanner> : null}
            {execute.isError ? <ErrorState message={formatApiError(execute.error)} /> : null}
            {finalize.isError ? <ErrorState message={formatApiError(finalize.error)} /> : null}
          </div>
        ) : null}
      </Card>

      <Card title="Declared comparison units">
        <Notice>
          POST comparison-units records caller-declared units. Eligibility, composition, and
          members must follow the existing contract. The UI does not evaluate matching.
        </Notice>
        <Field label="Units JSON" htmlFor="units_json">
          <Textarea id="units_json" value={unitsJson} onChange={(event) => setUnitsJson(event.target.value)} />
        </Field>
        <Button
          className="mt-3"
          disabled={!open || recordUnits.isPending}
          onClick={() => recordUnits.mutate()}
        >
          Record comparison units
        </Button>
        {recordUnits.isError ? <ErrorState message={formatApiError(recordUnits.error)} /> : null}
        {recordUnits.data ? <SuccessBanner>Comparison units recorded.</SuccessBanner> : null}
      </Card>

      <Card title="Evidence packet">
        <Notice>
          The API can record an evidence packet. There is no GET endpoint for packet contents.
          Results show the evidence packet identifier when one is attached to an outcome.
        </Notice>
        <Field label="Boundary outcome ID" htmlFor="packet_outcome">
          <Input id="packet_outcome" value={packetOutcomeId} onChange={(event) => setPacketOutcomeId(event.target.value)} />
        </Field>
        <Button
          className="mt-3"
          disabled={!isUuid(runId) || !isUuid(packetOutcomeId) || recordPacket.isPending}
          onClick={() => recordPacket.mutate()}
        >
          Record evidence packet
        </Button>
        {recordPacket.isError ? <ErrorState message={formatApiError(recordPacket.error)} /> : null}
        {recordPacket.data ? (
          <SuccessBanner>Evidence packet {recordPacket.data.evidence_packet_id} recorded.</SuccessBanner>
        ) : null}
      </Card>

      <ConfirmDialog
        open={confirm === "execute"}
        title="Execute matching evaluation?"
        description="This calls the existing execute endpoint. Matching rules are evaluated by the engine, not by the browser."
        confirmLabel="Execute"
        pending={execute.isPending}
        onCancel={() => setConfirm(null)}
        onConfirm={() => execute.mutate({ id: runId, finalize: true }, { onSettled: () => setConfirm(null) })}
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
    </div>
  );
}
