import type { ReactNode } from "react";
export function AppShell({ children, area }: { children: ReactNode; area: string }) { return <main className="mx-auto w-full max-w-7xl p-6"><header className="mb-8 border-b pb-4"><p className="text-sm text-muted-foreground">ServiceHub</p><h1 className="text-2xl font-semibold">{area}</h1></header>{children}</main>; }
