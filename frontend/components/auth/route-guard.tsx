"use client";
import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/use-auth";
import type { UserRole } from "@/lib/types/api";
export function RouteGuard({ children, role }: { children: ReactNode; role?: UserRole }) { const { user, isLoading } = useAuth(); const router = useRouter(); useEffect(() => { if (!isLoading && (!user || (role && user.role !== role))) router.replace(user?.role === "ADMIN" ? "/admin" : "/login"); }, [isLoading, role, router, user]); if (isLoading || !user || (role && user.role !== role)) return <p className="p-6">Loading session…</p>; return <>{children}</>; }
