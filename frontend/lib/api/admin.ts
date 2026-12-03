import { apiClient } from "@/lib/api/client";
import type { Booking, Paginated, Service, User } from "@/lib/types/api";
export const adminApi = {
  users: (page = 1) => apiClient.get<Paginated<User & { created_at: string }>>("/admin/users", { params: { page, page_size: 10 } }),
  services: (params: Record<string, string | number | boolean | undefined>) => apiClient.get<Paginated<Service>>("/admin/services", { params }),
  bookings: (params: Record<string, string | number | undefined>) => apiClient.get<Paginated<Booking>>("/admin/bookings", { params }),
  createService: (data: Omit<Service, "id" | "is_active">) => apiClient.post<Service>("/services", data),
  updateService: (id: string, data: Partial<Service>) => apiClient.patch<Service>(`/services/${id}`, data),
  deactivateService: (id: string) => apiClient.delete<Service>(`/services/${id}`),
  updateBookingStatus: (id: string, status: string) => apiClient.patch<Booking>(`/bookings/${id}/status`, { status }),
};
