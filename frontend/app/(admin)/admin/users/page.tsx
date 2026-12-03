"use client";
import { useEffect, useState } from "react";
import { adminApi } from "@/lib/api/admin";
import { apiError } from "@/lib/api/client";
import type { User, Paginated } from "@/lib/types/api";
import { Pager } from "@/components/shared/pager";
export default function UsersPage(){
  const [page,setPage]=useState(1);
  const [data,setData]=useState<Paginated<User & {created_at:string}> | null>(null);
  const [error,setError]=useState("");
  useEffect(()=>{let active=true; adminApi.users(page).then(r=>{if(active){setData(r.data);setError("");}}).catch(e=>{if(active)setError(apiError(e));});return()=>{active=false;};},[page]);
  return <section><h1 className="mb-6 text-2xl font-semibold">Users</h1>{error ? <p role="alert">{error}</p> : !data ? <p>Loading users…</p> : <><div className="overflow-x-auto"><table className="w-full text-left"><thead><tr>{["Name","Email","Role","Status","Registered"].map(h=><th className="p-3" key={h}>{h}</th>)}</tr></thead><tbody>{data.items.map(u=><tr key={u.id} className="border-t"><td className="p-3">{u.full_name}</td><td>{u.email}</td><td>{u.role}</td><td>{u.is_active?"Active":"Inactive"}</td><td>{new Date(u.created_at).toLocaleDateString()}</td></tr>)}</tbody></table></div>{!data.items.length&&<p>No users found.</p>}<Pager page={page} pages={data.total_pages} total={data.total} onChange={setPage}/></>}</section>;
}
