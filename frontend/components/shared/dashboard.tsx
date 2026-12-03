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
  return <section className="space-y-6"><h1 className="text-2xl font-semibold">Dashboard</h1><div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{Object.entries(metrics).map(([label,value])=><article className="rounded-xl border p-6" key={label}><p className="text-muted-foreground">{label}</p><p className="text-3xl font-semibold">{value}</p></article>)}</div><h2>Recent bookings</h2>{recent.length ? recent.map(b=><article className="flex justify-between border-b p-4" key={b.id}><span>{b.booking_date} · {b.start_time} · {b.price_snapshot}</span><StatusBadge status={b.status}/></article>) : <p>No bookings yet.</p>}</section>;
}
