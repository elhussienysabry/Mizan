export function isMatchingRunOpen(status: string, finalizedAt: string | null | undefined): boolean {
  return status === "RUNNING" && !finalizedAt;
}

export function isMatchingRunFinalized(status: string, finalizedAt: string | null | undefined): boolean {
  return Boolean(finalizedAt) && status !== "RUNNING";
}

export const OPEN_RUN_NOTICE =
  "This run has no terminal status. It is not a completed result and is not a valid comparison input. MIZAN does not automatically retry or resume an open run. Inspect stored records. If more work is needed, start a new declared run.";

export function openRunNotice(status: string, finalizedAt?: string | null): string | null {
  if ((status === "RUNNING" || status === "open") && !finalizedAt) {
    return OPEN_RUN_NOTICE;
  }
  return null;
}
