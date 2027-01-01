import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { ProvenanceBadge } from "@/components/finance/ProvenanceBadge";
import {
  ComparisonRunSelector,
  ComparisonSelector,
  RunSelector,
} from "@/components/selectors/catalogue-selectors";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { ContextualEmptyState } from "@/components/ui/contextual-empty-state";
import { Field, KeyValue } from "@/components/ui/fields";
import { Input, Textarea } from "@/components/ui/input";
import { PageHeader } from "@/components/ui/page-header";
import { DataTable, Td } from "@/components/ui/table";
import { TechnicalDetailsDisclosure } from "@/components/ui/technical-details";
import { ErrorState, LoadingState, Notice, SuccessBanner } from "@/components/ui/states";
import { MotionPage } from "@/components/ui/motion-page";
import { useSearchSelection } from "@/hooks/useSearchSelection";
import { api } from "@/lib/api/endpoints";
import { ApiClientError, formatApiError } from "@/lib/api/errors";
import type { ComparisonContextCreate, ComparisonResult, MatchingRunListItem } from "@/lib/api/types";
import { isUuid } from "@/lib/ids";
import { formatWhen, matchingRunDescription, matchingRunLabel, statusLabel } from "@/lib/labels";
import { queryKeys } from "@/lib/query-keys";
import { rememberId } from "@/lib/recent-ids";
import { useToast } from "@/components/ui/toast-context";

export function ComparisonPage() {
  const { push } = useToast();
  const queryClient = useQueryClient();
  const [baseline, setBaseline] = useState("");
  const [target, setTarget] = useState("");
  const [baselineRun, setBaselineRun] = useState<MatchingRunListItem | undefined>();
  const [targetRun, setTargetRun] = useState<MatchingRunListItem | undefined>();
  const [orders, setOrders] = useState(true);
  const [payments, setPayments] = useState(true);
  const [comparisonId, setComparisonId] = useSearchSelection("comparison");
  const [contextRunId, setContextRunId] = useSearchSelection("run");
  const [identityRef, setIdentityRef] = useState("ui-identity-v1");
  const [ordersComplete, setOrdersComplete] = useState(true);
  const [paymentsComplete, setPaymentsComplete] = useState(true);
  const contextPayload: ComparisonContextCreate = {
    identity_definition: {
      identity_definition_ref: identityRef.trim() || "ui-identity-v1",
      boundaries: [
        {
          boundary: "orders_to_payments",
          anchor_side: "first_stage",
          anchor_member_role: "CanonicalOrder",
          anchor_reference_category: "supplied_reference",
          anchor_reference_field: "order_reference",
        },
        {
          boundary: "payments_to_gateway_settlements",
          anchor_side: "first_stage",
          anchor_member_role: "CanonicalPaymentEvent",
          anchor_reference_category: "supplied_reference",
          anchor_reference_field: "gateway_reference",
        },
      ],
    },
    boundary_evaluations: [
      { boundary: "orders_to_payments", complete: ordersComplete },
      { boundary: "payments_to_gateway_settlements", complete: paymentsComplete },
    ],
  };
  const [contextJson, setContextJson] = useState("");
  const [confirmCreate, setConfirmCreate] = useState(false);

  const create = useMutation({
    mutationFn: () =>
      api.createComparison({
        baseline_run_id: baseline,
        target_run_id: target,
        requested_boundaries: [
          orders ? "orders_to_payments" : null,
          payments ? "payments_to_gateway_settlements" : null,
        ].filter((item): item is string => Boolean(item)),
      }),
    onSuccess: async (result) => {
      if (typeof result.comparison_id === "string") {
        setComparisonId(result.comparison_id);
        rememberId("comparison", result.comparison_id);
      }
      push("Comparison request stored.");
      await queryClient.invalidateQueries({ queryKey: ["comparisons"] });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });
  const recordContext = useMutation({
    mutationFn: () => {
      if (contextJson.trim()) {
        try {
          return api.recordComparisonContext(
            contextRunId,
            JSON.parse(contextJson) as ComparisonContextCreate,
          );
        } catch {
          throw new Error("Advanced comparison context must be valid JSON.");
        }
      }
      if (!identityRef.trim()) {
        throw new Error("Enter an identity definition name.");
      }
      return api.recordComparisonContext(contextRunId, contextPayload);
    },
    onSuccess: async () => {
      push("Comparison context recorded.");
      await queryClient.invalidateQueries({ queryKey: queryKeys.comparisonContext(contextRunId) });
    },
    onError: (error) => {
      push(formatApiError(error), "danger");
    },
  });
  const detail = useQuery({
    queryKey: queryKeys.comparison(comparisonId),
    queryFn: ({ signal }) => api.getComparison(comparisonId, signal),
    enabled: isUuid(comparisonId),
  });
  const recent = useQuery({
    queryKey: ["comparisons", "catalogue", ""],
    queryFn: ({ signal }) => api.listComparisons({ limit: 50, offset: 0 }, signal),
  });
  const contextQuery = useQuery({
    queryKey: queryKeys.comparisonContext(contextRunId),
    queryFn: ({ signal }) => api.getComparisonContext(contextRunId, signal),
    enabled: isUuid(contextRunId),
    retry: false,
  });
  const missingContext =
    contextQuery.error instanceof ApiClientError && contextQuery.error.status === 404;
  const attemptsQuery = useQuery({
    queryKey: queryKeys.comparisonAttempts(detail.data?.input_identity ? String(detail.data.input_identity) : "", 0),
    queryFn: ({ signal }) =>
      api.listComparisons(
        {
          input_identity: String(detail.data?.input_identity ?? ""),
          limit: 50,
          offset: 0,
        },
        signal,
      ),
    enabled: Boolean(detail.data?.input_identity),
  });

  const shown: ComparisonResult | undefined = detail.data ?? create.data;
  const incompatible =
    baseline && target && baseline === target
      ? "Choose two different matching runs."
      : baselineRun &&
          targetRun &&
          (baselineRun.run_status === "RUNNING" || targetRun.run_status === "RUNNING")
        ? "Both matching runs must be finalized before they can be compared."
        : "";

  return (
    <MotionPage className="grid min-w-0 gap-4">
      <PageHeader
        kicker="Cross-run review"
        title="Run comparison"
        description="Select two finalized matching runs, review their summaries, then request a comparison."
        crumbs={[{ label: "Overview", to: "/" }, { label: "Run comparison" }]}
      />
      <Notice>
        Comparison does not normalize cross-run identities. Differences in declared identity
        definitions are refused while Q-1 is pending. Unidentifiable or colliding outcomes are not
        classified while Q-2 is pending. Automatic initiation is not implemented while Q-3 is
        pending.
      </Notice>

      <Card title="Record comparison context">
        <Notice>
          Each run needs a declared identity definition and boundary evaluations before a
          comparison can proceed. Stored declarations are read back after they are recorded.
        </Notice>
        <div className="mt-3 grid gap-3">
          <RunSelector
            id="comparison-context-run"
            label="Select matching run"
            value={contextRunId}
            onChange={(id) => setContextRunId(id)}
          />
          <Field label="Identity definition name" htmlFor="identity_ref">
            <Input
              id="identity_ref"
              value={identityRef}
              onChange={(event) => setIdentityRef(event.target.value)}
            />
          </Field>
          <p className="text-sm text-ink-soft">
            Orders to payments is identified by the supplied order reference. Payments to gateway
            settlements is identified by the supplied gateway reference.
          </p>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={ordersComplete}
              onChange={(event) => setOrdersComplete(event.target.checked)}
            />
            Orders to payments evaluation is complete
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={paymentsComplete}
              onChange={(event) => setPaymentsComplete(event.target.checked)}
            />
            Payments to gateway settlements evaluation is complete
          </label>
          <TechnicalDetailsDisclosure title="Advanced comparison context">
            <Field label="Comparison context JSON" htmlFor="context_json">
              <Textarea
                id="context_json"
                value={contextJson}
                onChange={(event) => setContextJson(event.target.value)}
                placeholder="Leave empty to use the guided identity fields above"
              />
            </Field>
          </TechnicalDetailsDisclosure>
          <Button
            disabled={!isUuid(contextRunId)}
            loading={recordContext.isPending}
            onClick={() => recordContext.mutate()}
          >
            Record context
          </Button>
          {recordContext.isError ? <ErrorState message={formatApiError(recordContext.error)} /> : null}
          {recordContext.data ? <SuccessBanner>Comparison context recorded.</SuccessBanner> : null}
          {contextQuery.isLoading ? <LoadingState label="Loading stored comparison context" /> : null}
          {missingContext ? (
            <Notice>
              No comparison context is stored for this run yet. Record declarations before requesting
              a comparison.
            </Notice>
          ) : null}
          {contextQuery.isError && !missingContext ? (
            <ErrorState message={formatApiError(contextQuery.error)} />
          ) : null}
          {contextQuery.data ? (
            <div className="rounded-[2px] border border-line bg-surface p-3 text-sm">
              <p className="font-medium">Stored comparison context</p>
              <p>Identity: {contextQuery.data.identity_definition.identity_definition_ref}</p>
              <ul className="mt-2 grid gap-1 text-ink-soft">
                {Object.values(contextQuery.data.identity_definition.boundaries).map((item) => (
                  <li key={item.boundary}>
                    {item.boundary}: {item.anchor_member_role}
                    {item.anchor_reference_field ? ` · ${item.anchor_reference_field}` : ""}
                  </li>
                ))}
              </ul>
              <ul className="mt-2 grid gap-1 text-ink-soft">
                {contextQuery.data.boundary_evaluations.map((item) => (
                  <li key={item.boundary}>
                    {item.boundary}: {item.complete ? "complete" : "incomplete"}
                    {item.reason ? ` · ${item.reason}` : ""}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </div>
      </Card>

      <Card title="Request a comparison">
        <div className="grid gap-3 md:grid-cols-2">
          <ComparisonRunSelector
            id="baseline-run"
            label="Select first matching run"
            value={baseline}
            onChange={(id, run) => {
              setBaseline(id);
              setBaselineRun(run);
            }}
          />
          <ComparisonRunSelector
            id="target-run"
            label="Select second matching run"
            value={target}
            onChange={(id, run) => {
              setTarget(id);
              setTargetRun(run);
            }}
          />
        </div>
        {baselineRun ? (
          <p className="mt-3 text-sm text-ink-soft">
            First run: {matchingRunLabel(baselineRun)} · {matchingRunDescription(baselineRun)}
          </p>
        ) : null}
        {targetRun ? (
          <p className="text-sm text-ink-soft">
            Second run: {matchingRunLabel(targetRun)} · {matchingRunDescription(targetRun)}
          </p>
        ) : null}
        {incompatible ? <p className="mt-2 text-sm text-danger">{incompatible}</p> : null}
        <fieldset className="mt-3 grid gap-2">
          <legend className="text-sm font-medium">Requested boundaries</legend>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={orders} onChange={(event) => setOrders(event.target.checked)} />
            Orders ↔ Payments
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={payments} onChange={(event) => setPayments(event.target.checked)} />
            Payments ↔ Gateway Settlements
          </label>
        </fieldset>
        <Button
          className="mt-3"
          disabled={!baseline || !target || Boolean(incompatible) || (!orders && !payments)}
          onClick={() => setConfirmCreate(true)}
        >
          Request comparison
        </Button>
        {create.isError ? <ErrorState message={formatApiError(create.error)} /> : null}
      </Card>

      <Card title="Retrieve a comparison">
        <ComparisonSelector
          value={comparisonId}
          onChange={(id) => {
            setComparisonId(id);
            if (id) rememberId("comparison", id);
          }}
        />
      </Card>

      {detail.isLoading ? <LoadingState label="Loading comparison" /> : null}
      {detail.isError ? <ErrorState message={formatApiError(detail.error)} /> : null}
      {shown ? <ComparisonResultView result={shown} /> : <ContextualEmptyState title="No comparison loaded" />}
      {attemptsQuery.data && attemptsQuery.data.items.length > 0 ? (
        <Card title="Attempts for this comparison identity">
          <DataTable headers={["Attempt", "Completion", "Comparability"]}>
            {attemptsQuery.data.items.map((item, index) => (
              <tr key={String(item.comparison_id ?? index)}>
                <Td>{String(item.attempt_number ?? index + 1)}</Td>
                <Td>{statusLabel(String(item.completion_state ?? "—"))}</Td>
                <Td>{String(item.comparability_state ?? "—")}</Td>
              </tr>
            ))}
          </DataTable>
        </Card>
      ) : null}

      <Card title="Stored comparisons">
        {recent.isError ? <ErrorState message={formatApiError(recent.error)} /> : null}
        {recent.data?.items.length === 0 ? (
          <ContextualEmptyState title="No stored comparisons yet" />
        ) : null}
        {recent.data && recent.data.items.length > 0 ? (
          <DataTable headers={["Comparison", "Completion", "Comparability"]}>
            {recent.data.items.map((item) => (
              <tr key={item.comparison_id}>
                <Td>
                  <button
                    type="button"
                    className="text-accent underline"
                    onClick={() => setComparisonId(item.comparison_id)}
                  >
                    {statusLabel(item.completion_state)} · {formatWhen(item.created_at)}
                  </button>
                </Td>
                <Td>{statusLabel(item.completion_state)}</Td>
                <Td>{item.comparability_state}</Td>
              </tr>
            ))}
          </DataTable>
        ) : null}
      </Card>

      <ConfirmDialog
        open={confirmCreate}
        title="Request this run comparison?"
        description="The API evaluates compatibility. The browser does not pair outcomes or rewrite identities."
        confirmLabel="Request comparison"
        pending={create.isPending}
        onCancel={() => setConfirmCreate(false)}
        onConfirm={() => create.mutate(undefined, { onSettled: () => setConfirmCreate(false) })}
      />
    </MotionPage>
  );
}

function ComparisonResultView({ result }: { result: ComparisonResult }) {
  const items = result.items ?? [];
  const limitations = result.limitations ?? [];
  const technical = result.technical_conditions ?? [];
  const conditions = result.condition_comparisons ?? [];
  return (
    <div className="grid min-w-0 gap-4">
      <Card title="Comparison result">
        <dl className="grid gap-3 md:grid-cols-3">
          <KeyValue label="Completion" value={String(result.completion_state ?? "—")} />
          <KeyValue label="Comparability" value={String(result.comparability_state ?? "—")} />
          <KeyValue label="Has differences" value={String(result.has_differences ?? "—")} />
          <KeyValue label="Refusal" value={String(result.refusal_condition ?? "—")} />
          <KeyValue label="Inconsistency" value={String(result.inconsistency_status ?? "—")} />
        </dl>
        <div className="mt-3">
          <TechnicalDetailsDisclosure>
            <p>Comparison: {String(result.comparison_id ?? "—")}</p>
          </TechnicalDetailsDisclosure>
        </div>
      </Card>
      <Card title="Limitations">
        {String(result.comparability_state ?? "") === "Not Comparable" ||
        String(result.completion_state ?? "") === "Refused" ? (
          <Notice>
            This comparison is limited or refused. Differences are not classified beyond the stored
            comparison result, and provenance remains as recorded on each run.
          </Notice>
        ) : null}
        {limitations.length === 0 ? (
          <ContextualEmptyState title="No comparison limitations reported" />
        ) : (
          <DataTable headers={["Code", "Message"]}>
            {limitations.map((item, index) => (
              <tr key={`${String(item.code)}-${index}`}>
                <Td>{String(item.code ?? "—")}</Td>
                <Td>{String(item.message ?? "—")}</Td>
              </tr>
            ))}
          </DataTable>
        )}
      </Card>
      <Card title="Outcome changes">
        {items.length === 0 ? (
          <ContextualEmptyState title="No classified comparison items" />
        ) : (
          <DataTable headers={["Classification", "Identity", "Anchor", "Baseline provenance", "Target provenance"]}>
            {items.map((item, index) => (
              <tr key={`${String(item.identity_key)}-${index}`}>
                <Td>{String(item.classification ?? "—")}</Td>
                <Td>{String(item.identity_key ?? "—")}</Td>
                <Td>{String(item.anchor_reference ?? "—")}</Td>
                <Td>
                  <ProvenanceBadge value={item.baseline_provenance ? String(item.baseline_provenance) : null} />
                </Td>
                <Td>
                  <ProvenanceBadge value={item.target_provenance ? String(item.target_provenance) : null} />
                </Td>
              </tr>
            ))}
          </DataTable>
        )}
      </Card>
      <Card title="Financial condition comparisons">
        {conditions.length === 0 ? (
          <ContextualEmptyState title="No financial condition comparisons" />
        ) : (
          <DataTable headers={["Status", "Category", "Identity"]}>
            {conditions.map((item, index) => (
              <tr key={`${String(item.identity_key)}-${index}`}>
                <Td>{String(item.status ?? "—")}</Td>
                <Td>{String(item.category ?? "—")}</Td>
                <Td>{String(item.identity_key ?? "—")}</Td>
              </tr>
            ))}
          </DataTable>
        )}
      </Card>
      <Card title="Technical comparison conditions">
        {technical.length === 0 ? (
          <ContextualEmptyState title="No technical comparison conditions" />
        ) : (
          <DataTable headers={["Code", "Message"]}>
            {technical.map((item, index) => (
              <tr key={`${String(item.code)}-${index}`}>
                <Td>{String(item.code ?? "—")}</Td>
                <Td>{String(item.message ?? "—")}</Td>
              </tr>
            ))}
          </DataTable>
        )}
      </Card>
    </div>
  );
}
