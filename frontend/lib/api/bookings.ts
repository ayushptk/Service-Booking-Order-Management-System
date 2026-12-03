import { apiClient } from "@/lib/api/client";
import type { Booking, Paginated } from "@/lib/types/api";
export const bookingsApi = {
  create: (data: { service_id: string; booking_date: string; start_time: string; notes?: string }) => apiClient.post<Booking>("/bookings", data),
  cancel: (bookingId: string) => apiClient.post<Booking>(`/bookings/${bookingId}/cancel`),
  mine: (page = 1) => apiClient.get<Paginated<Booking>>("/bookings", { params: { page, page_size: 10 } }),
  minePage: (page: number, pageSize = 100) => apiClient.get<Paginated<Booking>>("/bookings", { params: { page, page_size: pageSize } }),
};
