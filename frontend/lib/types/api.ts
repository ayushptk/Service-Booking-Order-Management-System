export type UserRole = "CUSTOMER" | "ADMIN";
export type BookingStatus = "PENDING" | "CONFIRMED" | "IN_PROGRESS" | "COMPLETED" | "CANCELLED";
export interface User { id: string; full_name: string; email: string; role: UserRole; is_active: boolean }
export interface Service { id: string; name: string; slug: string; description: string | null; price: string; duration_minutes: number; is_active: boolean }
export interface Booking { id: string; user_id: string; service_id: string; booking_date: string; start_time: string; end_time: string; price_snapshot: string; status: BookingStatus }
export interface ApiError { error: { code: string; message: string; details?: unknown } }
export interface Paginated<T> { items: T[]; total: number; page: number; page_size: number; total_pages: number }
