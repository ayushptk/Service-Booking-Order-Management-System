"use client";
import { useState } from "react";
import { ArrowRight, CalendarDays, Eye, EyeOff, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { loginSchema } from "@/lib/validations/auth";
import { useAuth } from "@/hooks/use-auth";
import type { z } from "zod";
type Values = z.infer<typeof loginSchema>;
export default function LoginPage() {
  const router = useRouter();
  const { login, isLoading } = useAuth();
  const [showPassword, setShowPassword] = useState(false);
  const { register, handleSubmit, formState: { errors, isSubmitting }, setError } = useForm<Values>({ resolver: zodResolver(loginSchema) });
  const submit = async (values: Values) => { try { const user = await login(values.email, values.password); router.replace(user.role === "ADMIN" ? "/admin" : "/dashboard"); } catch { setError("root", { message: "Invalid email or password." }); } };
  return <div className="auth-stage"><div className="auth-panel">
    <aside className="auth-story" aria-label="ServiceHub introduction"><p className="auth-eyebrow">A simpler way to book what matters.</p><div className="auth-story-content"><div className="auth-orbit" aria-hidden="true"/><h2>Your next service<br/><em>starts here.</em></h2><p>Explore services, stay on top of appointments, and manage every booking in one place.</p><div className="auth-preview" aria-hidden="true"><div className="auth-preview-top"><span className="auth-preview-logo">✦</span><span>Upcoming appointment</span><CalendarDays size={18}/></div><div className="auth-preview-body"><span className="auth-preview-date">THU<br/><strong>18</strong></span><span><strong>Ready when you are</strong><small>Your service, right on schedule</small></span><span className="auth-preview-check">✓</span></div></div></div><p className="auth-story-footer"><ShieldCheck size={15}/> Your bookings, securely managed.</p></aside>
    <section className="auth-form-panel"><div className="auth-panel-head"><Link href="/" className="auth-wordmark"><span>✦</span> ServiceHub</Link><Link href="/register" className="auth-signup-link">Create account <ArrowRight size={15}/></Link></div><div className="auth-form-wrap"><p className="auth-form-kicker">WELCOME BACK</p><h1>Sign in</h1><p className="auth-form-intro">Access your appointments and services.</p><form onSubmit={handleSubmit(submit)} noValidate className="auth-login-form"><div><label htmlFor="email">Email address</label><input id="email" type="email" autoComplete="email" placeholder="you@example.com" aria-invalid={!!errors.email} {...register("email")}/>{errors.email && <p className="auth-field-error">{errors.email.message}</p>}</div><div><label htmlFor="password">Password</label><div className="auth-password"><input id="password" type={showPassword ? "text" : "password"} autoComplete="current-password" placeholder="Enter your password" aria-invalid={!!errors.password} {...register("password")}/><button type="button" onClick={()=>setShowPassword(!showPassword)} aria-label={showPassword ? "Hide password" : "Show password"}>{showPassword ? <EyeOff size={18}/> : <Eye size={18}/>}</button></div>{errors.password && <p className="auth-field-error">{errors.password.message}</p>}</div>{errors.root && <p role="alert" className="auth-submit-error">{errors.root.message}</p>}<button className="auth-submit" type="submit" disabled={isLoading || isSubmitting}>{isLoading || isSubmitting ? "Signing in…" : <>Sign in <ArrowRight size={18}/></>}</button></form><p className="auth-mobile-register">New to ServiceHub? <Link href="/register">Create an account</Link></p></div><div className="auth-panel-foot"><span>© {new Date().getFullYear()} ServiceHub</span><span>Made for easier appointments</span></div></section>
  </div></div>;
}
