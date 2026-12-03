import { apiClient } from "@/lib/api/client";
import type { User } from "@/lib/types/api";
export const authApi = {
  login: (data: { email: string; password: string }) => apiClient.post<{ access_token: string }>("/auth/login", data),
  register: (data: { full_name: string; email: string; password: string }) => apiClient.post<User>("/auth/register", data),
  me: () => apiClient.get<User>("/auth/me"),
};
