"use client";
import Link from "next/link";
import { LayoutDashboard, CalendarDays, Users, Wrench, Bell } from "lucide-react";
import type { ReactNode } from "react";
import { useAuth } from "@/hooks/use-auth";
import { usePathname } from "next/navigation";
const links = [["/admin", "Overview", LayoutDashboard], ["/admin/services", "Services", Wrench], ["/admin/bookings", "Bookings", CalendarDays], ["/admin/users", "Users", Users]] as const;
export function AdminShell({ children }: { children: ReactNode }) { const { user } = useAuth(); const pathname = usePathname(); const name = user?.full_name ?? ""; return <div className="admin-frame"><header className="topbar"><Link href="/admin" className="brand"><span className="brand-mark">✦</span> ServiceHub</Link><nav className="topnav">{links.map(([href,label,Icon])=><Link key={href} href={href} aria-current={pathname===href || (href!=="/admin" && pathname.startsWith(`${href}/`)) ? "page" : undefined} className={pathname===href || (href!=="/admin" && pathname.startsWith(`${href}/`)) ? "active" : ""}><Icon size={17}/>{label}</Link>)}</nav><div className="profile"><button className="icon-button" aria-label="Notifications"><Bell size={19}/></button><div className="avatar admin-avatar">{name.trim().slice(0,2).toUpperCase()}</div><div className="profile-copy"><strong>{name}</strong><span>Admin</span></div></div></header><main className="page-content">{children}</main></div>; }
