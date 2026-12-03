"use client";
import { createContext, useContext, useState, type ReactNode } from "react";
import { setAccessToken } from "@/lib/api/client";
import type { User } from "@/lib/types/api";
type AuthState = { user: User | null; token: string | null; signIn: (user: User, token: string) => void; signOut: () => void };
const AuthContext = createContext<AuthState | null>(null);
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null); const [token, setToken] = useState<string | null>(null);
  const signIn = (nextUser: User, nextToken: string) => { setUser(nextUser); setToken(nextToken); setAccessToken(nextToken); };
  const signOut = () => { setUser(null); setToken(null); setAccessToken(null); };
  return <AuthContext.Provider value={{ user, token, signIn, signOut }}>{children}</AuthContext.Provider>;
}
export function useAuth() { const context = useContext(AuthContext); if (!context) throw new Error("useAuth must be used inside AuthProvider"); return context; }
