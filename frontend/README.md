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

You can start editing the page by modifying `app/page.tsx`. The page auto-updates as you edit the file.

This project uses [`next/font`](https://nextjs.org/docs/app/building-your-application/optimizing/fonts) to automatically optimize and load [Geist](https://vercel.com/font), a new font family for Vercel.

## Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API.
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial.

You can check out [the Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## Deploy on Vercel

The easiest way to deploy your Next.js app is to use the [Vercel Platform](https://vercel.com/new?utm_medium=default-template&filter=next.js&utm_source=create-next-app&utm_campaign=create-next-app-readme) from the creators of Next.js.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.
