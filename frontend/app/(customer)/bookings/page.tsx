"use client";
import { useEffect,useState } from "react";
import { bookingsApi } from "@/lib/api/bookings";
import { apiError } from "@/lib/api/client";
import type { Booking, Paginated } from "@/lib/types/api";
import { Pager } from "@/components/shared/pager";
import { StatusBadge } from "@/components/customer/states";
export default function MyBookingsPage(){
 const [page,setPage]=useState(1),[reload,setReload]=useState(0);
 const [data,setData]=useState<Paginated<Booking>|null>(null);
 const [error,setError]=useState(""),[busy,setBusy]=useState(""),[message,setMessage]=useState("");
 useEffect(()=>{let active=true;bookingsApi.mine(page).then(r=>{if(active){setData(r.data);setError("");}}).catch(e=>{if(active)setError(apiError(e));});return()=>{active=false;};},[page,reload]);
 async function cancel(id:string){if(!window.confirm("Cancel this booking?"))return;setBusy(id);try{await bookingsApi.cancel(id);setMessage("Booking cancelled.");setReload(v=>v+1);}catch(e){setError(apiError(e));}finally{setBusy("");}}
 return <section className="space-y-4"><h1 className="text-2xl font-semibold">My bookings</h1>{message&&<p role="status">{message}</p>}{error&&<p role="alert">{error}</p>}{!data&&!error&&<p>Loading bookings…</p>}{data&&<>{!data.items.length&&<p>No bookings yet.</p>}{data.items.map(b=><article key={b.id} className="rounded-xl border p-5 space-y-3"><div className="flex justify-between"><span>{b.booking_date} · {b.start_time}–{b.end_time}</span><StatusBadge status={b.status}/></div><p>Price: {b.price_snapshot}</p><details><summary>Booking details</summary><p>Reference: {b.id}</p><p>Service: {b.service_id}</p></details>{["PENDING","CONFIRMED"].includes(b.status)&&<button disabled={!!busy} className="rounded border px-4 py-2" onClick={()=>void cancel(b.id)}>{busy===b.id?"Cancelling…":"Cancel booking"}</button>}</article>)}<Pager page={page} pages={data.total_pages} total={data.total} onChange={setPage}/></>}</section>;
}
