"use client";
import { useState, type FormEvent } from "react";
import type { Service } from "@/lib/types/api";
import { adminApi } from "@/lib/api/admin";
import { apiError } from "@/lib/api/client";
export function ServiceEditor({service,onClose,onSaved}:{service:Service|null;onClose:()=>void;onSaved:()=>void}){
 const [busy,setBusy]=useState(false),[error,setError]=useState("");
 async function submit(event:FormEvent<HTMLFormElement>){
  event.preventDefault();const form=new FormData(event.currentTarget);
  const payload={name:String(form.get("name")).trim(),slug:String(form.get("slug")),description:String(form.get("description")||""),price:String(form.get("price")),duration_minutes:Number(form.get("duration_minutes"))};
  if(payload.name.length<2){setError("Name must contain at least two characters.");return;}
  setBusy(true);try{if(service)await adminApi.updateService(service.id,{...payload,is_active:form.get("is_active")==="on"});else await adminApi.createService(payload);onSaved();}catch(e){setError(apiError(e));}finally{setBusy(false);}
 }
 return <dialog open aria-modal="true" aria-labelledby="editor-title" className="fixed inset-0 z-50 m-auto w-[min(95vw,32rem)] rounded-xl border bg-background p-6 shadow-xl"><form onSubmit={submit} className="space-y-4"><h2 id="editor-title" className="text-xl font-semibold">{service?"Edit service":"Create service"}</h2>{error&&<p role="alert">{error}</p>}<label className="block">Name<input required minLength={2} maxLength={150} name="name" defaultValue={service?.name} className="block w-full rounded border p-2"/></label><label className="block">Slug<input required pattern="[a-z0-9]+(-[a-z0-9]+)*" name="slug" defaultValue={service?.slug} className="block w-full rounded border p-2"/></label><label className="block">Description<textarea name="description" defaultValue={service?.description||""} className="block w-full rounded border p-2"/></label><label className="block">Price<input required type="number" min="0" max="99999999.99" step=".01" name="price" defaultValue={service?.price} className="block w-full rounded border p-2"/></label><label className="block">Duration (minutes)<input required type="number" min="1" max="1440" step="1" name="duration_minutes" defaultValue={service?.duration_minutes||60} className="block w-full rounded border p-2"/></label>{service&&<label><input type="checkbox" name="is_active" defaultChecked={service.is_active}/> Active</label>}<div className="flex gap-4"><button disabled={busy} className="rounded bg-primary px-4 py-2 text-primary-foreground">{busy?"Saving…":"Save"}</button><button type="button" disabled={busy} onClick={onClose}>Cancel</button></div></form></dialog>;
}
