"use client";
import Link from "next/link";
import { LayoutDashboard, CalendarDays, Users, Wrench, Bell } from "lucide-react";
import type { ReactNode } from "react";
const links = [["/admin", "Overview", LayoutDashboard], ["/admin/services", "Services", Wrench], ["/admin/bookings", "Bookings", CalendarDays], ["/admin/users", "Users", Users]] as const;
export function AdminShell({ children }: { children: ReactNode }) { return <div className="admin-frame"><header className="topbar"><Link href="/admin" className="brand"><span className="brand-mark">✦</span> ServiceHub</Link><nav className="topnav">{links.map(([href,label,Icon], index)=><Link key={href} href={href} className={index===0?"active":""}><Icon size={17}/>{label}</Link>)}</nav><div className="profile"><button className="icon-button" aria-label="Notifications"><Bell size={19}/></button><div className="avatar admin-avatar">AD</div><div className="profile-copy"><strong>Administrator</strong><span>admin@servicehub.app</span></div></div></header><main className="page-content">{children}</main></div>; }
