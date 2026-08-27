import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type {
  ApiKeyItem, AuditLogEntry, ScheduledInspection, User, UserRole, WebhookItem,
} from "@/lib/types";

export function useUsers() {
  return useQuery({ queryKey: ["users"], queryFn: () => api.get<User[]>("/users") });
}

export function useInviteUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { email: string; password: string; full_name: string; role: UserRole }) =>
      api.post<User>("/users", payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["users"] }),
  });
}

export function useUpdateUserRole() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, role }: { userId: string; role: UserRole }) =>
      api.patch<User>(`/users/${userId}/role?role=${role}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["users"] }),
  });
}

export function useAuditLogs() {
  return useQuery({ queryKey: ["audit-logs"], queryFn: () => api.get<AuditLogEntry[]>("/audit-logs") });
}

export function useScheduledInspections() {
  return useQuery({ queryKey: ["scheduled-inspections"], queryFn: () => api.get<ScheduledInspection[]>("/scheduled-inspections") });
}

export function useCreateScheduledInspection() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { asset_id: string; cron_expression: string; notes?: string }) =>
      api.post<ScheduledInspection>("/scheduled-inspections", payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["scheduled-inspections"] }),
  });
}

export function useDeleteScheduledInspection() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.del(`/scheduled-inspections/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["scheduled-inspections"] }),
  });
}

export function useApiKeys() {
  return useQuery({ queryKey: ["api-keys"], queryFn: () => api.get<ApiKeyItem[]>("/api-keys") });
}

export function useCreateApiKey() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => api.post<{ id: string; name: string; prefix: string; plaintext_key: string }>("/api-keys", { name }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["api-keys"] }),
  });
}

export function useRevokeApiKey() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.del(`/api-keys/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["api-keys"] }),
  });
}

export function useWebhooks() {
  return useQuery({ queryKey: ["webhooks"], queryFn: () => api.get<WebhookItem[]>("/webhooks") });
}

export function useCreateWebhook() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { url: string; event_types: string[] }) => api.post<WebhookItem>("/webhooks", payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["webhooks"] }),
  });
}

export function useDeleteWebhook() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.del(`/webhooks/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["webhooks"] }),
  });
}
