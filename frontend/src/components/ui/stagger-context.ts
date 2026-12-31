import { createContext, useContext } from "react";

export const StaggerContext = createContext(false);

export function useInsideStagger(): boolean {
  return useContext(StaggerContext);
}
