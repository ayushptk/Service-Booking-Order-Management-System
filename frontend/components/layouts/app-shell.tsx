"use client";

import type { ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Bell, CalendarDays, LayoutDashboard, Wrench } from "lucide-react";
import { useAuth } from "@/hooks/use-auth";
export function AppShell({ children }: { children: ReactNode; area: string }) {
  const { user } = useAuth(); const name = user?.full_name ?? ""; const pathname = usePathname();
  const links = [["/dashboard", "Dashboard", LayoutDashboard], ["/bookings", "Appointments", CalendarDays], ["/services", "Services", Wrench]] as const;
  return <main className="app-frame"><header className="topbar"><Link href="/dashboard" className="brand"><span className="brand-mark">✦</span> ServiceHub</Link><nav className="topnav">{links.map(([href,label,Icon])=>{const active=pathname===href || pathname.startsWith(`${href}/`);return <Link key={href} href={href} className={active?"active":""} aria-current={active?"page":undefined}><Icon size={17}/>{label}</Link>;})}</nav><div className="profile"><button className="icon-button" aria-label="Notifications"><Bell size={19}/></button><div className="avatar">{name.trim().slice(0,2).toUpperCase()}</div><div className="profile-copy"><strong>{name}</strong><span>Customer</span></div></div></header><div className="page-content">{children}</div></main>;
}
