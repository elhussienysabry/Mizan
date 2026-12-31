import { createContext, useContext } from "react";

export type ToastTone = "ok" | "danger";

export const ToastContext = createContext<{ push: (message: string, tone?: ToastTone) => void } | null>(
  null,
);

export function useToast() {
  const context = useContext(ToastContext);
  return context ?? { push: () => undefined };
}
