import {
  AlertTriangle,
  ChartColumn,
  Columns3,
  FileSearch,
  GitCompareArrows,
  LayoutDashboard,
  PlayCircle,
  Upload,
  type LucideIcon,
} from "lucide-react";

export type NavItem = {
  to: string;
  label: string;
  icon: LucideIcon;
};

export type NavGroup = {
  id: string;
  label: string;
  items: NavItem[];
};

export const NAV_GROUPS: NavGroup[] = [
  {
    id: "operations",
    label: "Operations",
    items: [
      { to: "/", label: "Overview", icon: LayoutDashboard },
      { to: "/ingestion", label: "Ingestion", icon: Upload },
      { to: "/matching-runs", label: "Matching runs", icon: PlayCircle },
      { to: "/results", label: "Results", icon: FileSearch },
    ],
  },
  {
    id: "investigation",
    label: "Investigation",
    items: [
      { to: "/analytics", label: "Analytics", icon: ChartColumn },
      { to: "/exceptions", label: "Exceptions", icon: AlertTriangle },
      { to: "/comparisons", label: "Run comparison", icon: GitCompareArrows },
    ],
  },
  {
    id: "technical",
    label: "Technical",
    items: [{ to: "/technical", label: "Technical processing", icon: Columns3 }],
  },
];

export const NAV_ITEMS = NAV_GROUPS.flatMap((group) => group.items);

export function titleForPath(pathname: string): string {
  const match = NAV_ITEMS.find((item) => (item.to === "/" ? pathname === "/" : pathname.startsWith(item.to)));
  return match?.label ?? "MIZAN";
}
