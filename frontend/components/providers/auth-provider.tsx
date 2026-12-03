"use client";
import { createContext, useEffect, useState, type ReactNode } from "react";
import { setAccessToken } from "@/lib/api/client";
import { authApi } from "@/lib/api/auth";
import type { User } from "@/lib/types/api";
import { useRouter } from "next/navigation";
export type AuthState = { user: User | null; isLoading: boolean; login: (email: string, password: string) => Promise<User>; register: (fullName: string, email: string, password: string) => Promise<User>; logout: () => void };
export const AuthContext = createContext<AuthState | null>(null);
export function AuthProvider({ children }: { children: ReactNode }) {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null); const [isLoading, setLoading] = useState(false);
  useEffect(() => {
    const expire = () => { setUser(null); setAccessToken(null); router.replace("/login?expired=1"); };
    window.addEventListener("session-expired", expire);
    return () => window.removeEventListener("session-expired", expire);
  }, [router]);
  const login = async (email: string, password: string) => { setLoading(true); try { const token = (await authApi.login({ email, password })).data.access_token; setAccessToken(token); const currentUser = (await authApi.me()).data; setUser(currentUser); return currentUser; } catch (error) { setAccessToken(null); throw error; } finally { setLoading(false); } };
  const register = async (fullName: string, email: string, password: string) => { setLoading(true); try { return (await authApi.register({ full_name: fullName, email, password })).data; } finally { setLoading(false); } };
  const logout = () => { setUser(null); setAccessToken(null); };
  return <AuthContext.Provider value={{ user, isLoading, login, register, logout }}>{children}</AuthContext.Provider>;
}
