import { useSearchParams } from "react-router-dom";

export function useSearchSelection(param: string) {
  const [params, setParams] = useSearchParams();
  const value = params.get(param) ?? "";

  const setValue = (next: string, extra?: Record<string, string | null>) => {
    const copy = new URLSearchParams(params);
    if (next) {
      copy.set(param, next);
    } else {
      copy.delete(param);
    }
    if (extra) {
      for (const [key, item] of Object.entries(extra)) {
        if (item) {
          copy.set(key, item);
        } else {
          copy.delete(key);
        }
      }
    }
    setParams(copy, { replace: true });
  };

  return [value, setValue] as const;
}
