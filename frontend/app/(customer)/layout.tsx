import { AppShell } from "@/components/layouts/app-shell";
import type { ReactNode } from "react";
export default function CustomerLayout({ children }: { children: ReactNode }) { return <AppShell area="Customer portal">{children}</AppShell>; }
