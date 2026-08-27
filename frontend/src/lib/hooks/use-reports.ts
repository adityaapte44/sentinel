import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { Report } from "@/lib/types";

export function useReport(inspectionId: string | undefined) {
  return useQuery({
    queryKey: ["reports", "inspection", inspectionId],
    queryFn: () => api.get<Report>(`/reports/inspection/${inspectionId}`),
    enabled: !!inspectionId,
    retry: false,
  });
}

export async function getReportDownloadUrl(reportId: string): Promise<string> {
  const res = await api.get<{ url: string }>(`/reports/${reportId}/download-url`);
  return res.url;
}
