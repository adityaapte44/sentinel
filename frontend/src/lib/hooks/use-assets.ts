import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { Asset, AssetSummary, AssetType } from "@/lib/types";

export function useAssets(params?: { asset_type?: AssetType; q?: string }) {
  const search = new URLSearchParams();
  if (params?.asset_type) search.set("asset_type", params.asset_type);
  if (params?.q) search.set("q", params.q);
  const qs = search.toString();

  return useQuery({
    queryKey: ["assets", params],
    queryFn: () => api.get<AssetSummary[]>(`/assets${qs ? `?${qs}` : ""}`),
  });
}

export function useAsset(assetId: string | undefined) {
  return useQuery({
    queryKey: ["assets", assetId],
    queryFn: () => api.get<Asset>(`/assets/${assetId}`),
    enabled: !!assetId,
  });
}

export function useCreateAsset() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: Partial<Asset> & { name: string; asset_type: AssetType }) =>
      api.post<Asset>("/assets", payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["assets"] }),
  });
}
