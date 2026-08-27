import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { DashboardSummary } from "@/lib/types";

export function useDashboardSummary() {
  return useQuery({
    queryKey: ["dashboard", "summary"],
    queryFn: () => api.get<DashboardSummary>("/dashboard/summary"),
  });
}

export async function exportDefectsCsv(): Promise<void> {
  const csv = await api.get<string>("/exports/defects.csv");
  const blob = new Blob([csv], { type: "text/csv" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "sentinel_defects.csv";
  a.click();
  URL.revokeObjectURL(url);
}
