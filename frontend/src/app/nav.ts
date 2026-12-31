import {
  AlertTriangle,
  ChartColumn,
  Columns3,
  FileSearch,
  GitCompareArrows,
  LayoutDashboard,
  PlayCircle,
  Upload,
} from "lucide-react";

export const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/analytics", label: "Analytics", icon: ChartColumn },
  { to: "/ingestion", label: "Ingestion", icon: Upload },
  { to: "/matching-runs", label: "Matching runs", icon: PlayCircle },
  { to: "/results", label: "Results", icon: FileSearch },
  { to: "/exceptions", label: "Exceptions", icon: AlertTriangle },
  { to: "/comparisons", label: "Run comparison", icon: GitCompareArrows },
  { to: "/technical", label: "Technical processing", icon: Columns3 },
] as const;

export function titleForPath(pathname: string): string {
  const match = NAV_ITEMS.find((item) => (item.to === "/" ? pathname === "/" : pathname.startsWith(item.to)));
  return match?.label ?? "MIZAN";
}
