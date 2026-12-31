import type { ReactNode } from "react";
import { Button } from "@/components/ui/button";

export function LoadingState({ label = "Loading" }: { label?: string }) {
  return (
    <div role="status" className="rounded-[2px] border border-dashed border-line bg-surface px-4 py-6">
      <div className="mb-3 h-2 w-28 animate-pulse rounded bg-elevated" />
      <div className="h-2 w-full max-w-md animate-pulse rounded bg-elevated" />
      <p className="mt-3 text-sm text-ink-soft">{label}…</p>
    </div>
  );
}

export function EmptyState({ title, detail }: { title: string; detail?: string }) {
  return (
    <div className="rounded-[2px] border border-dashed border-line bg-surface px-4 py-8 text-center">
      <p className="font-medium text-ink">{title}</p>
      {detail ? <p className="mt-1 text-sm text-ink-soft">{detail}</p> : null}
    </div>
  );
}

export function ErrorState({
  title = "Unable to load this view",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div role="alert" className="rounded-[2px] border border-danger/40 bg-danger/10 px-4 py-4">
      <p className="font-medium text-danger">{title}</p>
      <p className="mt-1 text-sm text-ink">{message}</p>
      {onRetry ? (
        <Button className="mt-3" variant="secondary" onClick={onRetry}>
          Retry
        </Button>
      ) : null}
    </div>
  );
}

export function SuccessBanner({ children }: { children: ReactNode }) {
  return (
    <p role="status" className="rounded-[2px] border border-success/40 bg-success/10 px-3 py-2 text-sm text-success">
      {children}
    </p>
  );
}

export function Notice({ children }: { children: ReactNode }) {
  return (
    <div className="min-w-0 break-words rounded-[2px] border border-warning/35 bg-warning/10 px-3 py-2 text-sm text-ink">
      {children}
    </div>
  );
}

export function Skeleton({ className = "h-16" }: { className?: string }) {
  return <div className={`animate-pulse rounded-[2px] bg-elevated ${className}`} />;
}
