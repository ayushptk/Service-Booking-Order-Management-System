import axios from "axios";

let accessToken: string | null = null;
let expiryTimer: ReturnType<typeof setTimeout> | undefined;

export const apiClient = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_BASE_URL || "https://service-booking-order-management.onrender.com/api/v1",
  timeout: 15000,
  headers: { "Content-Type": "application/json" },
});

apiClient.interceptors.request.use((config) => {
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`;
  return config;
});

export function setAccessToken(token: string | null) {
  clearTimeout(expiryTimer);
  accessToken = token;
  if (token && typeof window !== "undefined") {
    try {
      const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g,"+").replace(/_/g,"/")));
      const remaining = payload.exp * 1000 - Date.now();
      expiryTimer = setTimeout(() => { accessToken = null; window.dispatchEvent(new Event("session-expired")); }, Math.max(0, remaining));
    } catch { accessToken = null; window.dispatchEvent(new Event("session-expired")); }
  }
}

apiClient.interceptors.response.use(response => response, error => {
  if (error.response?.status === 401 && error.config?.headers?.Authorization && typeof window !== "undefined") {
    accessToken = null;
    window.dispatchEvent(new Event("session-expired"));
  }
  return Promise.reject(error);
});

export function apiError(error: unknown): string {
  if (axios.isAxiosError(error)) return error.response?.data?.error?.message || "Unable to reach the server. Please try again.";
  return "The request failed. Please try again.";
}
