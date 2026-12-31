export type RecentKind =
  | "ingestion"
  | "canonicalization"
  | "matching"
  | "exception"
  | "comparison";

const PREFIX = "mizan.recent.";
const LIMIT = 8;

export function rememberId(kind: RecentKind, id: string): void {
  const value = id.trim();
  if (!value) {
    return;
  }
  const current = listRecentIds(kind).filter((item) => item !== value);
  sessionStorage.setItem(PREFIX + kind, JSON.stringify([value, ...current].slice(0, LIMIT)));
}

export function listRecentIds(kind: RecentKind): string[] {
  try {
    const raw = sessionStorage.getItem(PREFIX + kind);
    if (!raw) {
      return [];
    }
    const parsed = JSON.parse(raw) as unknown;
    return Array.isArray(parsed) ? parsed.filter((item) => typeof item === "string") : [];
  } catch {
    return [];
  }
}
