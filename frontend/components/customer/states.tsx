import type { ReactNode } from "react";
export function PageState({ children }: { children: ReactNode }) { return <div className="rounded-lg border border-dashed p-8 text-center text-muted-foreground">{children}</div>; }
export function StatusBadge({ status }: { status: string }) { return <span className="rounded-full bg-secondary px-2 py-1 text-xs font-medium">{status.replaceAll("_", " ")}</span>; }
