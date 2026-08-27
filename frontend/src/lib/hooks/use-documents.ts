import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { DocumentItem, DocumentType, RagQueryResponse } from "@/lib/types";

export function useDocuments() {
  return useQuery({
    queryKey: ["documents"],
    queryFn: () => api.get<DocumentItem[]>("/documents"),
    refetchInterval: (query) => (query.state.data?.some((d) => d.status === "processing") ? 4000 : false),
  });
}

export function useUploadDocument() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ file, docType, title }: { file: File; docType: DocumentType; title?: string }) => {
      const form = new FormData();
      form.append("file", file);
      if (title) form.append("title", title);
      return api.postForm<DocumentItem>(`/documents?doc_type=${docType}`, form);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["documents"] }),
  });
}

export function useDeleteDocument() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.del(`/documents/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["documents"] }),
  });
}

export function useRagQuery() {
  return useMutation({
    mutationFn: (question: string) => api.post<RagQueryResponse>("/documents/query", { question, top_k: 6 }),
  });
}
