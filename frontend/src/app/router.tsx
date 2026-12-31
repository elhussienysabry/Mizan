import { createBrowserRouter } from "react-router-dom";
import { AppShell } from "@/app/AppShell";
import { AnalyticsPage } from "@/features/analytics/AnalyticsPage";
import { ComparisonPage } from "@/features/run-comparison/ComparisonPage";
import { DashboardPage } from "@/features/dashboard/DashboardPage";
import { ExceptionsPage } from "@/features/exceptions/ExceptionsPage";
import { IngestionPage } from "@/features/ingestion/IngestionPage";
import { MatchingRunsPage } from "@/features/matching-runs/MatchingRunsPage";
import { ResultsPage } from "@/features/results/ResultsPage";
import { TechnicalPage } from "@/features/technical-processing/TechnicalPage";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <AppShell />,
    children: [
      { index: true, element: <DashboardPage /> },
      { path: "analytics", element: <AnalyticsPage /> },
      { path: "ingestion", element: <IngestionPage /> },
      { path: "matching-runs", element: <MatchingRunsPage /> },
      { path: "results", element: <ResultsPage /> },
      { path: "exceptions", element: <ExceptionsPage /> },
      { path: "comparisons", element: <ComparisonPage /> },
      { path: "technical", element: <TechnicalPage /> },
    ],
  },
]);
