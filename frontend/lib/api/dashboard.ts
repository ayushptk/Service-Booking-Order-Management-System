import { apiClient } from "./client";
export interface DashboardTotals { total_bookings: number; upcoming: number; pending: number; confirmed: number; completed: number; total_customers?: number; total_services?: number }
export const dashboardApi = { get: (admin: boolean) => apiClient.get<DashboardTotals>(admin ? "/admin/dashboard" : "/dashboard") };
