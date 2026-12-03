"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { loginSchema } from "@/lib/validations/auth";
import { useAuth } from "@/hooks/use-auth";
import type { z } from "zod";
type Values = z.infer<typeof loginSchema>;
export default function LoginPage() { const router = useRouter(); const { login, isLoading } = useAuth(); const { register, handleSubmit, formState: { errors }, setError } = useForm<Values>({ resolver: zodResolver(loginSchema) }); const submit = async (values: Values) => { try { const user = await login(values.email, values.password); router.replace(user.role === "ADMIN" ? "/admin" : "/dashboard"); } catch { setError("root", { message: "Invalid email or password." }); } }; return <form onSubmit={handleSubmit(submit)} className="w-full max-w-sm space-y-4 rounded-lg border p-6"><h1 className="text-2xl font-semibold">Welcome back</h1><label className="block">Email<input className="mt-1 w-full rounded border p-2" type="email" {...register("email")} /></label>{errors.email && <p className="text-sm text-destructive">{errors.email.message}</p>}<label className="block">Password<input className="mt-1 w-full rounded border p-2" type="password" {...register("password")} /></label>{errors.password && <p className="text-sm text-destructive">{errors.password.message}</p>}{errors.root && <p className="text-sm text-destructive">{errors.root.message}</p>}<button className="w-full rounded bg-primary p-2 text-primary-foreground disabled:opacity-50" disabled={isLoading}>{isLoading ? "Signing in…" : "Sign in"}</button><p className="text-sm">New here? <Link className="underline" href="/register">Create an account</Link></p></form>; }
