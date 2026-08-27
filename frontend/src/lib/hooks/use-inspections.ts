import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { Frame, Inspection, InspectionStatus, Media, MediaType } from "@/lib/types";

export function useInspections(params?: { asset_id?: string; status_filter?: InspectionStatus }) {
  const search = new URLSearchParams();
  if (params?.asset_id) search.set("asset_id", params.asset_id);
  if (params?.status_filter) search.set("status_filter", params.status_filter);
  const qs = search.toString();

  return useQuery({
    queryKey: ["inspections", params],
    queryFn: () => api.get<Inspection[]>(`/inspections${qs ? `?${qs}` : ""}`),
  });
}

export function useInspection(inspectionId: string | undefined) {
  return useQuery({
    queryKey: ["inspections", inspectionId],
    queryFn: () => api.get<Inspection>(`/inspections/${inspectionId}`),
    enabled: !!inspectionId,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "processing" || status === "analyzing" || status === "pending" ? 4000 : false;
    },
  });
}

export function useInspectionMedia(inspectionId: string | undefined) {
  return useQuery({
    queryKey: ["inspections", inspectionId, "media"],
    queryFn: () => api.get<Media[]>(`/inspections/${inspectionId}/media`),
    enabled: !!inspectionId,
    refetchInterval: (query) =>
      query.state.data?.some((m) => m.status === "processing" || m.status === "uploaded") ? 4000 : false,
  });
}

export function useInspectionFrames(inspectionId: string | undefined) {
  return useQuery({
    queryKey: ["inspections", inspectionId, "frames"],
    queryFn: () => api.get<Frame[]>(`/inspections/${inspectionId}/frames`),
    enabled: !!inspectionId,
  });
}

export function useCreateInspection() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { asset_id: string; title: string; scheduled_for?: string | null }) =>
      api.post<Inspection>("/inspections", payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["inspections"] }),
  });
}

export async function uploadMediaFile(
  inspectionId: string,
  file: File,
  mediaType: MediaType,
  onProgress?: (pct: number) => void
): Promise<Media> {
  const presigned = await api.post<{ media_id: string; upload_url: string; s3_key: string }>(
    `/inspections/${inspectionId}/uploads`,
    { filename: file.name, content_type: file.type || "application/octet-stream", media_type: mediaType }
  );

  await new Promise<void>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("PUT", presigned.upload_url);
    xhr.setRequestHeader("Content-Type", file.type || "application/octet-stream");
    xhr.upload.onprogress = (evt) => {
      if (evt.lengthComputable && onProgress) onProgress(Math.round((evt.loaded / evt.total) * 100));
    };
    xhr.onload = () => (xhr.status >= 200 && xhr.status < 300 ? resolve() : reject(new Error("Upload failed")));
    xhr.onerror = () => reject(new Error("Upload failed"));
    xhr.send(file);
  });

  return api.post<Media>(`/inspections/${inspectionId}/uploads/${presigned.media_id}/complete`);
}
