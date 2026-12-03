import { AppShell } from "@/components/layouts/app-shell";
import type { ReactNode } from "react";
import { RouteGuard } from "@/components/auth/route-guard";
export default function CustomerLayout({ children }: { children: ReactNode }) { return <RouteGuard role="CUSTOMER"><AppShell area="Customer portal">{children}</AppShell></RouteGuard>; }
