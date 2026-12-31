export function isMatchingRunOpen(status: string, finalizedAt: string | null | undefined): boolean {
  return status === "RUNNING" && !finalizedAt;
}

export function isMatchingRunFinalized(status: string, finalizedAt: string | null | undefined): boolean {
  return Boolean(finalizedAt) && status !== "RUNNING";
}
