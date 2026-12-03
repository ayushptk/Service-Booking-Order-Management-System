import { z } from "zod";
export const loginSchema = z.object({ email: z.email(), password: z.string().min(8) });
export const registerSchema = loginSchema.extend({ full_name: z.string().trim().min(2).max(120), confirm_password: z.string() }).refine((value) => value.password === value.confirm_password, { path: ["confirm_password"], message: "Passwords do not match" });
