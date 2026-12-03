"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowUpRight, CalendarDays, ChevronLeft, ChevronRight, Search } from "lucide-react";
import { adminApi } from "@/lib/api/admin";
import { bookingsApi } from "@/lib/api/bookings";
import { apiError } from "@/lib/api/client";
import type { Booking } from "@/lib/types/api";

const dateKey = (date: Date) => `${date.getFullYear()}-${String(date.getMonth()+1).padStart(2,"0")}-${String(date.getDate()).padStart(2,"0")}`;
const mondayOf = (date: Date) => { const result = new Date(date.getFullYear(), date.getMonth(), date.getDate()); result.setDate(result.getDate() - (result.getDay()+6)%7); return result; };
const moveDate = (date: Date, days: number) => { const result = new Date(date); result.setDate(result.getDate()+days); return result; };
const timeLabel = (time: string) => { const [hour, minute] = time.split(":").map(Number); return `${hour%12 || 12}:${String(minute).padStart(2,"0")} ${hour >= 12 ? "PM" : "AM"}`; };

export function AppointmentCalendar({ admin }: { admin: boolean }) {
  const [weekStart, setWeekStart] = useState<Date | null>(null);
  const [month, setMonth] = useState<Date | null>(null);
  const [today, setToday] = useState("");
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const week = useMemo(() => weekStart ? Array.from({length:7}, (_, index) => moveDate(weekStart,index)) : [], [weekStart]);
  useEffect(() => { const timer = window.setTimeout(() => { const now = new Date(); setWeekStart(mondayOf(now)); setMonth(new Date(now.getFullYear(), now.getMonth(), 1)); setToday(dateKey(now)); }, 0); return () => window.clearTimeout(timer); }, []);
  useEffect(() => {
    if (!weekStart) return;
    let active = true;
    const fetchWeek = async () => {
      setLoading(true); setError("");
      try {
        const all: Booking[] = [];
        let count = 0;
        for (let page=1; page<=10; page++) {
          const response = admin
            ? await adminApi.bookings({page,page_size:100,date_from:dateKey(week[0]),date_to:dateKey(week[6]),sort_by:"booking_date",sort_order:"asc"})
            : await bookingsApi.minePage(page);
          if (!active) return;
          all.push(...response.data.items);
          count = response.data.total;
          if (page >= response.data.total_pages) break;
        }
        if (active) { setBookings(admin ? all : all.filter(item => item.booking_date >= dateKey(week[0]) && item.booking_date <= dateKey(week[6]))); setTotal(admin ? count : all.length); }
      } catch (cause) { if (active) setError(apiError(cause)); }
      finally { if (active) setLoading(false); }
    };
    void fetchWeek();
    return () => { active = false; };
  }, [admin, week, weekStart]);
  const activeBookings = bookings.filter(item => item.status !== "CANCELLED" && `${item.booking_date} ${item.start_time} ${item.service_id} ${item.id}`.toLowerCase().includes(search.toLowerCase()));
  const hours = Array.from(new Set(activeBookings.map(item => Number(item.start_time.slice(0,2))))).sort((a,b)=>a-b);
  if (!month || !weekStart) return <section className="schedule-card appointment-calendar"><p role="status">Loading calendar…</p></section>;
  const first = new Date(month.getFullYear(),month.getMonth(),1);
  const offset = (first.getDay()+6)%7;
  const days = Array.from({length:42},(_,index)=>moveDate(first,index-offset));
  return <section className="schedule-card appointment-calendar"><div className="calendar-heading"><div><h2>Scheduled appointments <span>({activeBookings.length})</span></h2><p>Browse appointments by week</p></div><Link className="icon-button" href={admin ? "/admin/bookings" : "/bookings"} aria-label="View all bookings"><ArrowUpRight size={18}/></Link></div><div className="calendar-layout"><aside className="mini-calendar"><div className="mini-calendar-heading"><strong>{month.toLocaleString("en-US",{month:"long",year:"numeric"})}</strong><div><button aria-label="Previous month" onClick={()=>setMonth(new Date(month.getFullYear(),month.getMonth()-1,1))}><ChevronLeft size={16}/></button><button aria-label="Next month" onClick={()=>setMonth(new Date(month.getFullYear(),month.getMonth()+1,1))}><ChevronRight size={16}/></button></div></div><div className="mini-calendar-grid">{["M","T","W","T","F","S","S"].map((day,index)=><span className="mini-weekday" key={index}>{day}</span>)}{days.map(day=><button key={dateKey(day)} className={`${day.getMonth()!==month.getMonth()?"outside":""} ${dateKey(day)===today?"today":""} ${dateKey(day)>=dateKey(week[0]) && dateKey(day)<=dateKey(week[6])?"selected":""}`} onClick={()=>{setWeekStart(mondayOf(day));setMonth(new Date(day.getFullYear(),day.getMonth(),1));}} aria-label={`Show week of ${day.toDateString()}`}>{day.getDate()}</button>)}</div></aside><div className="calendar-main"><div className="calendar-tools"><label><Search size={17}/><input value={search} onChange={event=>setSearch(event.target.value)} placeholder="Search booking ID or service ID" aria-label="Search appointments"/></label><div><button aria-label="Previous week" onClick={()=>setWeekStart(moveDate(weekStart,-7))}><ChevronLeft size={17}/></button><button aria-label="Next week" onClick={()=>setWeekStart(moveDate(weekStart,7))}><ChevronRight size={17}/></button></div></div>{error ? <p role="alert" className="calendar-message">{error}</p> : loading ? <p role="status" className="calendar-message">Loading appointments…</p> : <div className="calendar-scroll"><div className="calendar-grid" style={{gridTemplateColumns:"70px repeat(7, minmax(145px, 1fr))"}}><span className="calendar-corner"/>{week.map(day=><div className="calendar-day" key={dateKey(day)}>{day.toLocaleDateString("en-US",{day:"numeric",month:"short",weekday:"short"})}</div>)}{hours.length ? hours.flatMap(hour=>[<div className="calendar-hour" key={`${hour}-label`}>{timeLabel(`${String(hour).padStart(2,"0")}:00`)}</div>,...week.map(day=><div className="calendar-cell" key={`${hour}-${dateKey(day)}`}>{activeBookings.filter(item=>item.booking_date===dateKey(day) && Number(item.start_time.slice(0,2))===hour).map(item=><Link href={admin?`/admin/bookings`:`/bookings`} key={item.id} className={`appointment-event ${item.status.toLowerCase()}`}><span className="appointment-event-title"><CalendarDays size={14}/> Booking #{item.id.slice(0,6)}</span><span>{timeLabel(item.start_time)} – {timeLabel(item.end_time)}</span><small>{item.status.replaceAll("_"," ")}</small></Link>)}</div>)]) : <div className="calendar-empty"><CalendarDays size={22}/><p>No scheduled appointments this week.</p></div>}</div></div>}</div></div><p className="calendar-footnote">{total > 1000 ? "Showing the first 1,000 bookings. Open bookings for the full history." : "Cancelled bookings are hidden from this schedule."}</p></section>;
}
