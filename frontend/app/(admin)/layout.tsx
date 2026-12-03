import type { ReactNode } from "react";
import { RouteGuard } from "@/components/auth/route-guard";
import { AdminShell } from "@/components/admin/admin-shell";
export default function AdminLayout({ children }: { children: ReactNode }) { return <RouteGuard role="ADMIN"><AdminShell>{children}</AdminShell></RouteGuard>; }
