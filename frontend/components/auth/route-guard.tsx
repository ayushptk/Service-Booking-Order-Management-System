"use client";
import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/use-auth";
import type { UserRole } from "@/lib/types/api";
export function RouteGuard({ children, role }: { children: ReactNode; role?: UserRole }) { const { user, isLoading } = useAuth(); const router = useRouter(); useEffect(() => { if (!isLoading && (!user || (role && user.role !== role))) router.replace(user?.role === "ADMIN" ? "/admin" : "/login"); }, [isLoading, role, router, user]); if (isLoading || !user || (role && user.role !== role)) return <main className="flex min-h-screen items-center justify-center bg-[#f7f6f2]" role="status" aria-label="Loading session"><div className="flex flex-col items-center gap-5"><div className="relative grid h-16 w-16 place-items-center"><span className="absolute inset-0 animate-spin rounded-full border-[3px] border-[#f3e9c9] border-t-[#e9b93f] motion-reduce:animate-none"/><span className="grid h-11 w-11 place-items-center rounded-full bg-[#f8d35b] text-2xl text-[#332c1b]">✦</span></div><span className="sr-only">Loading session</span></div></main>; return <>{children}</>; }
