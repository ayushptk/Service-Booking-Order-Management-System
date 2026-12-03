# Architecture guide

## Backend

`app/api` owns HTTP transport; `app/services` owns transactions and business rules; `app/models` owns SQLAlchemy mappings; `app/core` owns configuration, security, errors, and pagination. Authentication resolves a database-backed user from a signed JWT. RBAC dependencies then enforce customer/admin permissions separately.

The booking path calculates `end_time` and `price_snapshot` server-side. PostgreSQL's exclusion constraint is the final concurrency authority; application pre-checks are not relied upon for slot safety.

## API

The API is mounted under `/api/v1`. Errors use `{ "error": { "code", "message", "details" } }`. Authentication uses bearer tokens; admin routes require the database-backed admin role. The public Swagger, ReDoc, and OpenAPI routes are disabled.

## Frontend

`frontend/app/(auth)` contains public authentication routes; `(customer)` contains customer routes; `(admin)` contains protected admin routes. Group directory names do not affect URLs. `[serviceId]` is the dynamic service-detail route. Pages/layouts default to Server Components; forms, API interaction, context, and guards are Client Components.

The current frontend keeps short-lived access tokens only in memory. It does not use localStorage. Persistent sessions require a BFF/refresh-token design with secure HTTP-only cookies and CSRF defenses.

## Interview prompts

- **Why FastAPI?** Typed request/response contracts, dependency injection, OpenAPI generation, and async-ready Python ergonomics.
- **Why SQLAlchemy?** Explicit relationships/constraints with composable queries and Alembic integration.
- **JWT/RBAC?** JWT signature/expiry authenticates a subject; the backend reloads that user, then role dependencies authorize each operation.
- **Unauthorized booking modifications?** Customer ID is from the verified principal, ownership is checked server-side, and lifecycle mutation is role-gated.
- **Concurrent conflicts?** A PostgreSQL partial GiST exclusion constraint atomically rejects overlapping active intervals; error `23P01` becomes `409`.
- **Transactions?** Services commit atomic changes, roll back integrity failures, and lifecycle transitions lock the booking row.
- **Redis/scaling?** Add Redis for rate limiting, cacheable catalog reads, jobs, and distributed locks where needed; horizontally scale stateless API instances behind a load balancer, keep PostgreSQL managed, and use connection pooling/read replicas as demand grows.
