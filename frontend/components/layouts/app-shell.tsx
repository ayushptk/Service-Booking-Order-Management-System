import type { ReactNode } from "react";
import Link from "next/link";
import { Bell, CalendarDays, LayoutDashboard, Wrench } from "lucide-react";
import { useAuth } from "@/hooks/use-auth";
export function AppShell({ children }: { children: ReactNode; area: string }) {
  const { user } = useAuth(); const name = user?.full_name ?? "";
  return <main className="app-frame"><header className="topbar"><Link href="/dashboard" className="brand"><span className="brand-mark">✦</span> ServiceHub</Link><nav className="topnav"><Link className="active" href="/dashboard"><LayoutDashboard size={17}/>Dashboard</Link><Link href="/bookings"><CalendarDays size={17}/>Appointments</Link><Link href="/services"><Wrench size={17}/>Services</Link></nav><div className="profile"><button className="icon-button" aria-label="Notifications"><Bell size={19}/></button><div className="avatar">{name.trim().slice(0,2).toUpperCase()}</div><div className="profile-copy"><strong>{name}</strong><span>Customer</span></div></div></header><div className="page-content">{children}</div></main>;
}
