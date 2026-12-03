"use client";
import { useEffect,useState } from "react";
import { servicesApi } from "@/lib/api/services";
import { apiError } from "@/lib/api/client";
import type { Service,Paginated } from "@/lib/types/api";
import { ServiceCard } from "@/components/customer/service-card";
import { Pager } from "@/components/shared/pager";
export default function ServicesPage(){
 const [page,setPage]=useState(1),[query,setQuery]=useState({search:"",min_price:"",max_price:"",sort_by:"created_at",sort_order:"desc"});
 const [data,setData]=useState<Paginated<Service>|null>(null),[error,setError]=useState(""),[loading,setLoading]=useState(true);
 useEffect(()=>{let active=true;const timer=setTimeout(()=>{setLoading(true);servicesApi.list({...query,min_price:query.min_price||undefined,max_price:query.max_price||undefined,search:query.search||undefined,page,page_size:12}).then(r=>{if(active){setData(r.data);setError("");}}).catch(e=>{if(active)setError(apiError(e));}).finally(()=>{if(active)setLoading(false);});},250);return()=>{active=false;clearTimeout(timer);};},[page,query]);
 function change(key:string,value:string){setPage(1);setQuery(q=>({...q,[key]:value}));}
 return <section className="space-y-6"><h1 className="text-2xl font-semibold">Browse services</h1><div className="flex flex-wrap gap-3"><input aria-label="Search services" placeholder="Search services" className="rounded border p-2" value={query.search} onChange={e=>change("search",e.target.value)}/>{(["min_price","max_price"] as const).map(k=><input key={k} aria-label={k} placeholder={k==="min_price"?"Minimum price":"Maximum price"} type="number" min="0" step=".01" className="rounded border p-2" value={query[k]} onChange={e=>change(k,e.target.value)}/>)}<select aria-label="Sort by" value={query.sort_by} onChange={e=>change("sort_by",e.target.value)}><option value="created_at">Created date</option><option value="price">Price</option></select><select aria-label="Sort direction" value={query.sort_order} onChange={e=>change("sort_order",e.target.value)}><option value="asc">Ascending</option><option value="desc">Descending</option></select></div>{error?<p role="alert">{error}</p>:loading?<p role="status">Loading services…</p>:data&&<>{!data.items.length&&<p>No matching services.</p>}<div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">{data.items.map(s=><ServiceCard key={s.id} service={s}/>)}</div><Pager page={page} pages={data.total_pages} total={data.total} onChange={setPage}/></>}</section>;
}
