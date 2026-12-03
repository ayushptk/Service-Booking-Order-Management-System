import { AppShell } from "@/components/layouts/app-shell";
import type { ReactNode } from "react";
export default function AdminLayout({ children }: { children: ReactNode }) { return <AppShell area="Administration">{children}</AppShell>; }
