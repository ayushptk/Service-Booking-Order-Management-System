"use client";
import Link from "next/link";
import { LayoutDashboard, CalendarDays, Users, Wrench } from "lucide-react";
import type { ReactNode } from "react";
const links = [["/admin", "Overview", LayoutDashboard], ["/admin/services", "Services", Wrench], ["/admin/bookings", "Bookings", CalendarDays], ["/admin/users", "Users", Users]] as const;
export function AdminShell({ children }: { children: ReactNode }) { return <div className="min-h-screen md:grid md:grid-cols-[15rem_1fr]"><aside className="border-b p-4 md:border-b-0 md:border-r"><h1 className="mb-6 text-xl font-semibold">ServiceHub Admin</h1><nav className="grid gap-1">{links.map(([href, label, Icon]) => <Link key={href} href={href} className="flex items-center gap-2 rounded px-3 py-2 hover:bg-secondary"><Icon size={18}/>{label}</Link>)}</nav></aside><div><header className="border-b px-6 py-4 text-sm text-muted-foreground">Protected administrator workspace</header><main className="p-6">{children}</main></div></div>; }
