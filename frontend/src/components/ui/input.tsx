import type { InputHTMLAttributes, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

const fieldClass =
  "h-9 w-full rounded-[2px] border border-line bg-board-deep px-3 text-sm text-ink placeholder:text-muted transition-[border-color,box-shadow,background-color] duration-150 hover:border-line-strong hover:bg-surface focus-visible:border-accent/60 focus-visible:shadow-[var(--shadow-focus)]";

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cn(fieldClass, className)} {...props} />;
}

export function Select({ className, ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={cn(fieldClass, className)} {...props} />;
}

export function Textarea({ className, ...props }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className={cn(
        "min-h-24 w-full rounded-[2px] border border-line bg-board-deep px-3 py-2 font-mono text-xs text-ink placeholder:text-muted transition-[border-color,box-shadow] duration-150 hover:border-line-strong focus-visible:border-accent/60 focus-visible:shadow-[var(--shadow-focus)]",
        className,
      )}
      {...props}
    />
  );
}
