import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { DamageType, Defect, DefectStatus, Severity } from "@/lib/types";

export function useDefects(params?: {
  asset_id?: string;
  inspection_id?: string;
  severity?: Severity;
  damage_type?: DamageType;
}) {
  const search = new URLSearchParams();
  if (params?.asset_id) search.set("asset_id", params.asset_id);
  if (params?.inspection_id) search.set("inspection_id", params.inspection_id);
  if (params?.severity) search.set("severity", params.severity);
  if (params?.damage_type) search.set("damage_type", params.damage_type);
  const qs = search.toString();

  return useQuery({
    queryKey: ["defects", params],
    queryFn: () => api.get<Defect[]>(`/defects${qs ? `?${qs}` : ""}`),
  });
}

export function useUpdateDefect() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: { status?: DefectStatus; severity?: Severity } }) =>
      api.patch<Defect>(`/defects/${id}`, payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["defects"] }),
  });
}
