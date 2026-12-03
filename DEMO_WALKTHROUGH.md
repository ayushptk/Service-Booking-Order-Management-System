# ServiceHub demo walkthrough

## Verified completion

The remaining-work implementation adds admin service create/edit dialogs, activation controls, customer cancellation, service price/search/sort filters and pagination, protected user listing, database aggregate dashboards, and session-expiration handling.

Public service listing now returns `items`, `total`, `page`, `page_size`, and `total_pages`; its frontend client was migrated together. Query arguments: `search`, `min_price`, `max_price`, `availability`, `sort_by=price|created_at`, `sort_order=asc|desc`. Public results remain active-only. Admin listings can include inactive services.

Dashboard totals come from SQL aggregate queries across all records, scoped by customer ID for customer dashboards. Failed requests show errors instead of fabricated zero totals. Upcoming appointments are pending/confirmed bookings whose scheduled date/time has not passed, interpreted in the database session's business timezone.

## Authentication

JWTs remain in memory. Their expiry schedules a sign-out; protected API 401 responses also clear the session and redirect to `/login?expired=1`. Client expiry decoding is only UX: signature validation and authorization remain on the backend. Refreshing the browser still requires login; persistent sessions are not introduced here.

## Real PostgreSQL concurrency result

An initial simultaneous-insert experiment exposed a PostgreSQL exclusion-check deadlock. The booking workflow now locks the service row before reading availability, duration and price. Competing creations for that service serialize; the GiST constraint still rejects overlap. This also coordinates with service update/deactivation row locks.

The live test used two independent database sessions: one booking succeeded, one returned a booking conflict, and an adjacent interval succeeded. Test-owned users, service and bookings were removed afterward. No existing records were deleted.

## Reproduce verification

With development PostgreSQL configured in `backend/.env`:

```powershell
cd backend
$env:RUN_LIVE_POSTGRES='1'
.\.venv\Scripts\python.exe -m pytest tests -q
```

Executed result: **56 passed**. The live test is opt-in; do not target production. Existing third-party deprecation warnings remain.

Start the backend on port 8000 and Next.js on port 3000 using the README commands, then:

```powershell
cd frontend
npm install
npx playwright test --reporter=list
npm run build
```

Chrome must be installed. Playwright uses real APIs and temporary randomly named admin/customer accounts created by `backend/tests/demo_fixture.py`. Credentials are held in the runner's memory. Cleanup removes only those test-owned records. Screenshots are saved in `screenshots/` at the repository root. The script must run against the same development database as the API.

## Five-minute video outline

1. Show login and explain server-side JWT/RBAC checks.
2. As admin, create a service, edit its price and review active/inactive filtering and pagination.
3. Show actual dashboard totals and the protected user list.
4. As customer, search/filter services, select a service and submit a date/time booking.
5. Show history and cancel an eligible booking. Explain why completed bookings cannot be cancelled.
6. Demonstrate expired-session redirect and an invalid form submission.
7. Show Swagger, the three-table ER diagram, and the successful live concurrency test.

## Captured screenshots

- `screenshots/admin-services.png`
- `screenshots/admin-users.png`
- `screenshots/admin-dashboard.png`
- `screenshots/customer-services.png`
- `screenshots/customer-bookings.png`

These show real API responses from temporary demo records. Review screenshots for any other local account information before publishing. A narrated video is not recorded by this test; use the outline above for your submission recording.
