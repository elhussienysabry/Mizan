import { cn } from "@/lib/utils";

const tones: Record<string, string> = {
  default: "bg-canvas text-ink border-line",
  ok: "bg-[#e8f5ec] text-ok border-[#b7d7c2]",
  warn: "bg-[#fff6e5] text-warn border-[#ead3a2]",
  danger: "bg-[#fdecec] text-danger border-[#e3b6b6]",
  info: "bg-[#e8f3f2] text-accent border-[#b7d4d2]",
};

export function Badge({
  children,
  tone = "default",
}: {
  children: string;
  tone?: keyof typeof tones;
}) {
  return (
    <span className={cn("inline-flex rounded border px-2 py-0.5 text-xs font-medium", tones[tone])}>
      {children}
    </span>
  );
}
