"use client";
import { useEffect, useState } from "react";
import { dashboardApi, DashboardTotals } from "@/lib/api/dashboard";
import { apiError } from "@/lib/api/client";
import { AppointmentCalendar } from "@/components/shared/appointment-calendar";
import { CalendarDays, CheckCircle2, Clock3, Users, Wrench } from "lucide-react";
import { useAuth } from "@/hooks/use-auth";
export function Dashboard({ admin = false }: { admin?: boolean }) {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardTotals | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    dashboardApi.get(admin)
      .then(totals => { if(active) setData(totals.data); })
      .catch(e => { if(active) setError(apiError(e)); });
    return () => { active = false; };
  }, [admin]);
  if(error) return <p role="alert">{error}</p>;
  if(!data) return <p role="status">Loading dashboard…</p>;
  const metrics = admin ? [{label:"Customers",value:data.total_customers,Icon:Users},{label:"Services",value:data.total_services,Icon:Wrench},{label:"Bookings",value:data.total_bookings,Icon:CalendarDays},{label:"Pending",value:data.pending,Icon:Clock3},{label:"Confirmed",value:data.confirmed,Icon:CheckCircle2},{label:"Completed",value:data.completed,Icon:CheckCircle2}] : [{label:"Bookings",value:data.total_bookings,Icon:CalendarDays},{label:"Upcoming",value:data.upcoming,Icon:CalendarDays},{label:"Pending",value:data.pending,Icon:Clock3},{label:"Confirmed",value:data.confirmed,Icon:CheckCircle2},{label:"Completed",value:data.completed,Icon:CheckCircle2}];
  return <section className="space-y-7"><div><p className="mb-1 text-sm font-medium text-muted-foreground">Overview</p><h1 className="text-3xl font-semibold tracking-tight">Welcome, {user?.full_name}</h1><p className="mt-2 text-sm text-muted-foreground">Here’s what’s happening with your {admin ? "service business" : "appointments"} today.</p></div><div className={`grid gap-3 ${admin ? "grid-cols-2 lg:grid-cols-3 xl:grid-cols-6" : "grid-cols-2 lg:grid-cols-5"}`}>{metrics.map(({label,value,Icon})=><article className="metric-card compact-metric" key={label}><span className="metric-icon"><Icon size={17}/></span><p className="metric-label">{label}</p><p className="metric-value">{value}</p></article>)}</div><AppointmentCalendar admin={admin}/></section>;
}
