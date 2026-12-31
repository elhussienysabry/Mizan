import { cn } from "@/lib/utils";

const tones: Record<string, string> = {
  default: "border-line bg-elevated text-ink-soft",
  ok: "border-success/40 bg-success/15 text-success",
  warn: "border-warning/40 bg-warning/15 text-warning",
  danger: "border-danger/40 bg-danger/15 text-danger",
  info: "border-info/40 bg-info/15 text-info",
};

export function Badge({
  children,
  tone = "default",
  title,
}: {
  children: string;
  tone?: keyof typeof tones;
  title?: string;
}) {
  return (
    <span
      title={title}
      className={cn("inline-flex rounded-[2px] border px-2 py-0.5 text-xs font-medium", tones[tone])}
    >
      {children}
    </span>
  );
}
