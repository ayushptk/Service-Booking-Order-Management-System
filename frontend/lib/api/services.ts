import { apiClient } from "@/lib/api/client";
import type { Service, Paginated } from "@/lib/types/api";
export const servicesApi = {
  list: (params: Record<string, string | number | boolean | undefined>) => apiClient.get<Paginated<Service>>("/services", { params }),
  get: (serviceId: string) => apiClient.get<Service>(`/services/${serviceId}`),
};
