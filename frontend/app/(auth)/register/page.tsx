"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { registerSchema } from "@/lib/validations/auth";
import { useAuth } from "@/hooks/use-auth";
import type { z } from "zod";
type Values = z.infer<typeof registerSchema>;
export default function RegisterPage() { const router = useRouter(); const { register: createAccount, isLoading } = useAuth(); const { register, handleSubmit, formState: { errors }, setError } = useForm<Values>({ resolver: zodResolver(registerSchema) }); const submit = async (values: Values) => { try { await createAccount(values.full_name, values.email, values.password); router.replace("/login?registered=1"); } catch { setError("root", { message: "Unable to create account. Try another email." }); } }; return <form onSubmit={handleSubmit(submit)} className="w-full max-w-sm space-y-4 rounded-lg border p-6"><h1 className="text-2xl font-semibold">Create account</h1>{(["full_name", "email", "password", "confirm_password"] as const).map((field) => <label key={field} className="block capitalize">{field.replace("_", " ")}<input className="mt-1 w-full rounded border p-2" type={field.includes("password") ? "password" : field === "email" ? "email" : "text"} {...register(field)} /></label>)}{Object.values(errors).map((error) => <p key={error.message} className="text-sm text-destructive">{error.message}</p>)}<button className="w-full rounded bg-primary p-2 text-primary-foreground disabled:opacity-50" disabled={isLoading}>{isLoading ? "Creating…" : "Create account"}</button><p className="text-sm">Already registered? <Link className="underline" href="/login">Sign in</Link></p></form>; }
