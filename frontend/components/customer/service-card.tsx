import Link from "next/link";
import type { Service } from "@/lib/types/api";
export function ServiceCard({ service }: { service: Service }) { return <article className="rounded-lg border p-5"><h2 className="font-semibold">{service.name}</h2><p className="mt-2 line-clamp-2 text-sm text-muted-foreground">{service.description || "No description available."}</p><div className="mt-4 flex items-center justify-between"><span>${service.price} · {service.duration_minutes} min</span><Link className="text-sm font-medium underline" href={`/services/${service.id}`}>View details</Link></div></article>; }
