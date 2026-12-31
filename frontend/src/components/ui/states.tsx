import type { ReactNode } from "react";
import { Button } from "@/components/ui/button";

export function LoadingState({ label = "Loading" }: { label?: string }) {
  return (
    <p role="status" className="rounded-md border border-line bg-white px-4 py-6 text-sm text-muted">
      {label}…
    </p>
  );
}

export function EmptyState({ title, detail }: { title: string; detail?: string }) {
  return (
    <div className="rounded-md border border-dashed border-line bg-white px-4 py-8 text-center">
      <p className="font-medium">{title}</p>
      {detail ? <p className="mt-1 text-sm text-muted">{detail}</p> : null}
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
    <div role="alert" className="rounded-md border border-[#e3b6b6] bg-[#fdecec] px-4 py-4">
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
    <p role="status" className="rounded-md border border-[#b7d7c2] bg-[#e8f5ec] px-3 py-2 text-sm text-ok">
      {children}
    </p>
  );
}

export function Notice({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-md border border-[#ead3a2] bg-[#fff6e5] px-3 py-2 text-sm text-ink">
      {children}
    </div>
  );
}
