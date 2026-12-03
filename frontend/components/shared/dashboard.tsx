"use client";
import { useEffect, useState } from "react";
import { dashboardApi, DashboardTotals } from "@/lib/api/dashboard";
import { apiError } from "@/lib/api/client";
import { adminApi } from "@/lib/api/admin";
import { bookingsApi } from "@/lib/api/bookings";
import type { Booking } from "@/lib/types/api";
import { StatusBadge } from "@/components/customer/states";
export function Dashboard({ admin = false }: { admin?: boolean }) {
  const [data, setData] = useState<DashboardTotals | null>(null);
  const [recent, setRecent] = useState<Booking[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    Promise.all([dashboardApi.get(admin), admin ? adminApi.bookings({page:1,page_size:5,sort_by:"created_at",sort_order:"desc"}) : bookingsApi.mine()])
      .then(([totals, bookings]) => { if(active){setData(totals.data); setRecent(bookings.data.items.slice(0,5));} })
      .catch(e => { if(active) setError(apiError(e)); });
    return () => { active = false; };
  }, [admin]);
  if(error) return <p role="alert">{error}</p>;
  if(!data) return <p role="status">Loading dashboard…</p>;
  const metrics = admin ? {Customers:data.total_customers, Services:data.total_services, Bookings:data.total_bookings, Pending:data.pending, Confirmed:data.confirmed, Completed:data.completed} : {Bookings:data.total_bookings, Upcoming:data.upcoming, Pending:data.pending, Confirmed:data.confirmed, Completed:data.completed};
  return <section className="space-y-7"><div><p className="mb-1 text-sm font-medium text-muted-foreground">Overview</p><h1 className="text-3xl font-semibold tracking-tight">Good morning, {admin ? "Administrator" : "there"}</h1><p className="mt-2 text-sm text-muted-foreground">Here’s what’s happening with your {admin ? "service business" : "appointments"} today.</p></div><div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{Object.entries(metrics).map(([label,value])=><article className="metric-card" key={label}><span className="metric-icon">↗</span><p className="metric-label">{label}</p><p className="metric-value">{value}</p></article>)}</div><section className="schedule-card"><div className="mb-5 flex items-center justify-between"><div><h2 className="text-lg font-semibold">Scheduled appointments <span className="text-sm font-normal text-muted-foreground">({recent.length})</span></h2><p className="mt-1 text-sm text-muted-foreground">Your latest booking activity</p></div><button className="icon-button" aria-label="View all appointments">↗</button></div>{recent.length ? <div className="space-y-2">{recent.map(b=><article className="flex items-center justify-between rounded-xl bg-[#faf9f5] p-4" key={b.id}><span className="text-sm">{b.booking_date} · {b.start_time} · {b.price_snapshot}</span><StatusBadge status={b.status}/></article>)}</div> : <div className="rounded-xl bg-[#faf9f5] p-10 text-center text-sm text-muted-foreground">No appointments yet.</div>}</section></section>;
}
