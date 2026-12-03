"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { servicesApi } from "@/lib/api/services";
import type { Service } from "@/lib/types/api";
import { PageState } from "@/components/customer/states";
export default function ServiceDetailsPage({ params }: { params: Promise<{ serviceId: string }> }) { const [service, setService] = useState<Service | null>(null); const [error, setError] = useState(""); useEffect(() => { void params.then(({ serviceId }) => servicesApi.get(serviceId).then((r) => setService(r.data)).catch(() => setError("This service is unavailable."))); }, [params]); if (error) return <PageState>{error}</PageState>; if (!service) return <PageState>Loading service…</PageState>; return <article className="max-w-2xl space-y-5"><div><h2 className="text-3xl font-semibold">{service.name}</h2><p className="mt-3 text-muted-foreground">{service.description}</p></div><div className="grid grid-cols-3 gap-3 rounded-lg bg-secondary p-4"><span>${service.price}</span><span>{service.duration_minutes} min</span><span>{service.is_active ? "Available" : "Unavailable"}</span></div>{service.is_active && <Link className="inline-block rounded bg-primary px-4 py-2 text-primary-foreground" href={`/bookings/new?serviceId=${service.id}`}>Book now</Link>}</article>; }
