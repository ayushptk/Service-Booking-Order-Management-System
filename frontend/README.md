# ServiceHub frontend

## Architecture

- `app/(auth)`: login and registration routes; the group name is not part of the URL.
- `app/(customer)`: customer portal layout and `/dashboard`, `/services`, `/services/[serviceId]`, `/bookings`, and `/bookings/new` routes.
- `app/(admin)`: administrator layout and `/admin`, `/admin/services`, `/admin/bookings`, and `/admin/users` routes.
- `components/layouts`: reusable structural shells; `components/providers` contains client-only providers.
- `lib/api`: Axios client and endpoint modules. The bearer token stays in React memory, not browser persistent storage.
- `lib/types`: backend-aligned TypeScript contracts. `lib/validations`: Zod schemas for React Hook Form adapters.

Pages and layouts are Server Components by default. Add `"use client"` only to interactive form, context, hook, or browser-API components; `AuthProvider` is client-side for that reason. The `[serviceId]` folder is a dynamic route segment and receives the identifier through `params`.

Set `NEXT_PUBLIC_API_BASE_URL` in `.env.local` from `.env.example`. The Axios client reads this public build-time value; secrets must never use `NEXT_PUBLIC_` names.

## Getting Started

First, run the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
# or
bun dev
```

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

The customer and admin pages use the same backend API. Configure the backend's `FRONTEND_URL` to the exact browser origin for CORS. Never put database credentials or JWT secrets in frontend environment variables.

## Deploy on Vercel

Set Vercel's root directory to `frontend` and configure `NEXT_PUBLIC_API_BASE_URL` for the deployed API before building. See the repository's deployment guide for backend environment and database migration settings.
