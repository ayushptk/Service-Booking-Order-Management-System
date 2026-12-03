import type { ReactNode } from "react";
import Link from "next/link";
export function AppShell({ children, area }: { children: ReactNode; area: string }) { return <main className="mx-auto w-full max-w-7xl p-6"><header className="mb-8 border-b pb-4"><p className="text-sm text-muted-foreground">ServiceHub</p><h1 className="text-2xl font-semibold">{area}</h1><nav className="mt-4 flex gap-6"><Link href="/dashboard">Dashboard</Link><Link href="/services">Services</Link><Link href="/bookings">My bookings</Link></nav></header>{children}</main>; }
