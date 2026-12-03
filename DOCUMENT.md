# ServiceHub — System Architecture & Engineering Documentation

> **Project:** Service Booking & Order Management System (`Serviceshub`)  
> **Database:** PostgreSQL (via `psycopg` v3)

---

## Progress Tracker

| Part | Scope | Status |
| :--- | :--- | :--- |
| **Part 1** | Repository, Backend & Environment Setup | Completed |
| **Part 2** | Database Design & Architecture (PostgreSQL + ER Diagram) | Completed |
| **Part 3** | Backend Architecture (FastAPI Layering, Versioning & DI) | Completed |
| **Part 4** | Configuration & Database Connection (Settings, Pooling & PostgreSQL) | Completed |
| **Part 5** | SQLAlchemy Models (Users, Services & Bookings) | Completed |
| **Part 6** | Alembic Database Migrations | Completed (live database application pending configuration) |
| **Part 7** | Authentication and JWT | Completed |
| **Part 8** | Role-Based Access Control | Completed |
| **Part 9** | Service Management APIs | Completed |
| **Part 10** | Booking Creation and Business Logic | Completed |
| **Part 11** | Booking Lifecycle and Cancellation | Completed |
| **Part 5** | SQLAlchemy Models & Alembic Migrations | Not Started |

---

## Part 1 — Existing Backend Baseline (Verified)

- **Backend Framework:** FastAPI application in [`backend/app/main.py`](backend/app/main.py) with CORS configured for `FRONTEND_URL` (`http://localhost:3000`) and health endpoints (`/`, `/health`, `/api/v1/health`).
- **Configuration:** [`backend/app/core/config.py`](backend/app/core/config.py) defines `Settings` using `pydantic_settings` with `database_url` defaulting to `postgresql+psycopg://postgres:postgres@localhost:5432/serviceshub`.
- **Database Tooling (Installed, Not Yet Modeled):** `sqlalchemy==2.1.9`, `alembic==1.20.1`, and `psycopg[binary]==3.3.9` are declared in [`backend/requirements.txt`](backend/requirements.txt).
- **Frontend:** Next.js application in `frontend/`.

---

## Part 2 — Database Design and Architecture

### 1. Entity Relationship Explanation

The relational model is normalized (3NF) around **three core entities** with no redundant or speculative tables:

1. **`users`** — Stores registered accounts (`CUSTOMER` and `ADMIN`), authentication credentials, active status, and account audit timestamps.
2. **`services`** — Stores the service catalog offered on ServiceHub (name, URL slug, description, current monetary price, duration in minutes, active status, and timestamps).
3. **`bookings`** — Stores customer service reservations, linking one user (`user_id`) and one service (`service_id`), along with scheduling fields, lifecycle status, customer notes, and an immutable `price_snapshot`.

#### Cardinality & Ownership Rules

- **`users` (1) $\longrightarrow$ `bookings` (N):** One user can create zero or many bookings over time. Every booking must belong to exactly one user (`user_id NOT NULL`).
- **`services` (1) $\longrightarrow$ `bookings` (N):** One service can be booked zero or many times. Every booking must reference exactly one service (`service_id NOT NULL`).
- **`users` $\longleftrightarrow$ `services` (via `bookings`):** A user may book the same service multiple times on different dates/times, so `(user_id, service_id)` is **not** unique on `bookings`.
- **Ownership & Authorization:**
  - `CUSTOMER` users own only bookings where `bookings.user_id = current_user.id` and cannot view or modify another customer's bookings.
  - `ADMIN` users manage the service catalog (`services`) and can view/manage all `bookings` across customers.

---

### 2. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS {
        uuid id PK "DEFAULT gen_random_uuid()"
        varchar full_name "NOT NULL, 2..120 chars"
        varchar email UK "NOT NULL, lowercase unique"
        text hashed_password "NOT NULL"
        user_role role "NOT NULL, CUSTOMER | ADMIN"
        boolean is_active "NOT NULL, DEFAULT true"
        timestamptz created_at "NOT NULL, DEFAULT now()"
        timestamptz updated_at "NOT NULL, DEFAULT now()"
    }

    SERVICES {
        uuid id PK "DEFAULT gen_random_uuid()"
        varchar name "NOT NULL, 2..150 chars"
        varchar slug UK "NOT NULL, URL-safe unique"
        text description "Nullable"
        numeric price "NOT NULL, NUMERIC(10,2) >= 0"
        integer duration_minutes "NOT NULL, 1..1440"
        boolean is_active "NOT NULL, DEFAULT true"
        timestamptz created_at "NOT NULL, DEFAULT now()"
        timestamptz updated_at "NOT NULL, DEFAULT now()"
    }

    BOOKINGS {
        uuid id PK "DEFAULT gen_random_uuid()"
        uuid user_id FK "NOT NULL, ON DELETE RESTRICT"
        uuid service_id FK "NOT NULL, ON DELETE RESTRICT"
        date booking_date "NOT NULL"
        time start_time "NOT NULL"
        time end_time "NOT NULL, > start_time"
        numeric price_snapshot "NOT NULL, NUMERIC(10,2) >= 0"
        text notes "Nullable"
        booking_status status "NOT NULL, DEFAULT PENDING"
        timestamptz created_at "NOT NULL, DEFAULT now()"
        timestamptz updated_at "NOT NULL, DEFAULT now()"
    }

    USERS ||--o{ BOOKINGS : "creates"
    SERVICES ||--o{ BOOKINGS : "is reserved by"
```

---

### 3. Database Schema Specification

#### Domain Enums

- **`user_role`**: `'CUSTOMER'`, `'ADMIN'`
- **`booking_status`**: `'PENDING'`, `'CONFIRMED'`, `'IN_PROGRESS'`, `'COMPLETED'`, `'CANCELLED'`

#### Table 1: `users`

| Column | PostgreSQL Type | Nullable | Default | Constraints & Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | Primary key. |
| `full_name` | `VARCHAR(120)` | `NOT NULL` | — | Display name; `CHECK (length(btrim(full_name)) >= 2)`. |
| `email` | `VARCHAR(255)` | `NOT NULL` | — | Login email; `CHECK (email = lower(email))` + case-insensitive unique index. |
| `hashed_password` | `TEXT` | `NOT NULL` | — | Password hash (Argon2/bcrypt via `pwdlib`); `TEXT` avoids truncating future hash formats. |
| `role` | `user_role` | `NOT NULL` | `'CUSTOMER'` | Role-based access control (`CUSTOMER` or `ADMIN`). |
| `is_active` | `BOOLEAN` | `NOT NULL` | `TRUE` | Soft deactivation flag preserving historical booking attribution. |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | UTC-normalized creation timestamp. |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | UTC-normalized last update timestamp (updated by trigger / ORM). |

#### Table 2: `services`

| Column | PostgreSQL Type | Nullable | Default | Constraints & Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | Primary key. |
| `name` | `VARCHAR(150)` | `NOT NULL` | — | Service display title; `CHECK (length(btrim(name)) >= 2)`. |
| `slug` | `VARCHAR(160)` | `NOT NULL` | — | Unique URL-safe identifier; `UNIQUE`, `CHECK (slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$')`. |
| `description` | `TEXT` | `NULL` | `NULL` | Optional detailed service description. |
| `price` | `NUMERIC(10, 2)` | `NOT NULL` | — | Exact fixed-point decimal price; `CHECK (price >= 0)`. |
| `duration_minutes` | `INTEGER` | `NOT NULL` | — | Standard duration in minutes; `CHECK (duration_minutes > 0 AND duration_minutes <= 1440)`. |
| `is_active` | `BOOLEAN` | `NOT NULL` | `TRUE` | Controls catalog availability without deleting past-booked services. |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | UTC-normalized creation timestamp. |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | UTC-normalized last update timestamp. |

#### Table 3: `bookings`

| Column | PostgreSQL Type | Nullable | Default | Constraints & Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | Primary key. |
| `user_id` | `UUID` | `NOT NULL` | — | FK $\to$ `users(id) ON DELETE RESTRICT`. Identifies booking owner. |
| `service_id` | `UUID` | `NOT NULL` | — | FK $\to$ `services(id) ON DELETE RESTRICT`. Identifies booked service. |
| `booking_date` | `DATE` | `NOT NULL` | — | Scheduled calendar date. |
| `start_time` | `TIME` | `NOT NULL` | — | Scheduled start time. |
| `end_time` | `TIME` | `NOT NULL` | — | Scheduled end time; `CHECK (end_time > start_time)`. |
| `price_snapshot` | `NUMERIC(10, 2)` | `NOT NULL` | — | Exact copy of `services.price` at booking creation; `CHECK (price_snapshot >= 0)`. |
| `notes` | `TEXT` | `NULL` | `NULL` | Optional customer instructions or order notes. |
| `status` | `booking_status` | `NOT NULL` | `'PENDING'` | Booking lifecycle state (`PENDING`, `CONFIRMED`, `IN_PROGRESS`, `COMPLETED`, `CANCELLED`). |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | UTC-normalized creation timestamp. |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | UTC-normalized last update timestamp. |

---

### 4. Primary Key & Foreign Key Explanation

#### Primary Keys (`UUID`)
- All three tables use `UUID` primary keys generated via PostgreSQL's built-in `gen_random_uuid()`.
- **Why `UUID` instead of `SERIAL` / `BIGSERIAL`:**
  - Prevents sequential ID enumeration in API URLs (e.g., `/bookings/101`, `/bookings/102`).
  - Avoids exposing user or order growth metrics externally.
  - Simplifies future distributed ID generation or multi-environment data merging.

#### Foreign Keys & Deletion Behavior (`ON DELETE RESTRICT`)
- `bookings.user_id` $\to$ `users.id` (`ON DELETE RESTRICT`)
- `bookings.service_id` $\to$ `services.id` (`ON DELETE RESTRICT`)
- **Why `ON DELETE RESTRICT`:**
  - **`ON DELETE CASCADE` is unsafe:** Deleting a user or service would silently erase historical orders and financial audit records (`price_snapshot`).
  - **`ON DELETE SET NULL` is invalid:** Every booking requires an owning customer and a valid service (`NOT NULL`).
  - **Lifecycle handling:** Users and services are deactivated via `is_active = FALSE` (soft deactivation) rather than hard-deleted, preserving referential integrity and all historical bookings.

---

### 5. Index & Constraint Strategy

PostgreSQL creates indexes for `PRIMARY KEY` and `UNIQUE` constraints automatically, **but does not automatically index foreign keys**. The following indexes and constraints are required:

| Table | Name | Definition / Type | Purpose |
| :--- | :--- | :--- | :--- |
| `users` | `uq_users_email_lower` | `UNIQUE (lower(email))` (B-tree) | Guarantees case-insensitive email uniqueness and fast authentication lookups. |
| `users` | `idx_users_role_active` | `(role) WHERE is_active = TRUE` (Partial B-tree) | Accelerates admin queries filtering active accounts by role. |
| `services` | `uq_services_slug` | `UNIQUE (slug)` (B-tree) | Ensures unique URL slugs and fast slug-based lookups. |
| `services` | `idx_services_active_name` | `(name) WHERE is_active = TRUE` (Partial B-tree) | Speeds up public service catalog queries (`is_active = TRUE ORDER BY name`). |
| `bookings` | `idx_bookings_user_date` | `(user_id, booking_date DESC, start_time DESC)` (Composite B-tree) | Speeds up customer *"My Bookings"* history queries and FK checks. |
| `bookings` | `idx_bookings_service_date_status` | `(service_id, booking_date, status)` (Composite B-tree) | Speeds up daily availability checks and admin schedule filtering. |
| `bookings` | `excl_bookings_no_overlap` | `EXCLUDE USING gist (service_id WITH =, tsrange(booking_date + start_time, booking_date + end_time, '[)') WITH &&) WHERE (status <> 'CANCELLED')` | Atomically prevents double-booked overlapping slots for the same service. |

#### Check Constraints Summary
- `users`: non-empty `full_name`; lowercase-normalized `email`.
- `services`: non-empty `name`; valid lowercase hyphenated `slug`; `price >= 0`; `duration_minutes` between `1` and `1440`.
- `bookings`: `end_time > start_time`; `price_snapshot >= 0`.

---

### 6. Booking Integrity, Pricing Snapshot & Concurrency Considerations

#### Historical Price Preservation (`price_snapshot`)
- Service prices in `services.price` represent the **current catalog price** and can be updated by an `ADMIN` at any time.
- When a booking is created, the backend copies `services.price` into `bookings.price_snapshot` inside the same database transaction.
- All booking receipts, order totals, and revenue queries read `bookings.price_snapshot`, never `services.price`, guaranteeing historical bookings retain their original price.
- **Monetary Precision:** Both `price` and `price_snapshot` use `NUMERIC(10, 2)` (exact fixed-point decimal) rather than `FLOAT`/`DOUBLE PRECISION`, avoiding IEEE-754 binary rounding errors.

#### Concurrent Booking Prevention
- Application-level pre-checks (`SELECT` before `INSERT`) are vulnerable to **TOCTOU race conditions** when two users submit overlapping requests simultaneously.
- To prevent double-booking at the database engine level, `bookings` uses PostgreSQL's **`btree_gist`** extension and a **partial GiST exclusion constraint**:
  - `service_id WITH =` scopes conflict detection per service.
  - `tsrange(booking_date + start_time, booking_date + end_time, '[)') WITH &&` uses half-open `[)` intervals so back-to-back bookings (`10:00–11:00` and `11:00–12:00`) do **not** conflict, while overlapping windows (`10:00–11:00` and `10:30–11:30`) are rejected.
  - `WHERE (status <> 'CANCELLED')` ensures cancelled bookings release their time slot immediately for future bookings.
  - Concurrent conflicting writes fail atomically with PostgreSQL `exclusion_violation` (`23P01`), which the API layer maps cleanly to `409 Conflict`.
- Additionally, creating a booking wraps the `services` lookup (`WHERE id = :service_id AND is_active = TRUE`) and `bookings` insert in a single transaction so bookings cannot be created against deactivated services.

---

### 7. Reference PostgreSQL DDL (Design Verification Only)

> **Note:** Provided as the authoritative database design specification. SQLAlchemy models and Alembic migrations will be implemented in Part 3.

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TYPE user_role AS ENUM ('CUSTOMER', 'ADMIN');
CREATE TYPE booking_status AS ENUM (
    'PENDING',
    'CONFIRMED',
    'IN_PROGRESS',
    'COMPLETED',
    'CANCELLED'
);

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name       VARCHAR(120) NOT NULL,
    email           VARCHAR(255) NOT NULL,
    hashed_password TEXT NOT NULL,
    role            user_role NOT NULL DEFAULT 'CUSTOMER',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_users_full_name_nonempty CHECK (length(btrim(full_name)) >= 2),
    CONSTRAINT chk_users_email_lowercase    CHECK (email = lower(email))
);

CREATE UNIQUE INDEX uq_users_email_lower ON users (lower(email));
CREATE INDEX idx_users_role_active ON users (role) WHERE is_active = TRUE;

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TABLE services (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name             VARCHAR(150) NOT NULL,
    slug             VARCHAR(160) NOT NULL,
    description      TEXT,
    price            NUMERIC(10, 2) NOT NULL,
    duration_minutes INTEGER NOT NULL,
    is_active        BOOLEAN NOT NULL DEFAULT TRUE,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_services_slug            UNIQUE (slug),
    CONSTRAINT chk_services_name_nonempty  CHECK (length(btrim(name)) >= 2),
    CONSTRAINT chk_services_slug_format    CHECK (slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
    CONSTRAINT chk_services_price_nonneg   CHECK (price >= 0),
    CONSTRAINT chk_services_duration_valid CHECK (duration_minutes > 0 AND duration_minutes <= 1440)
);

CREATE INDEX idx_services_active_name ON services (name) WHERE is_active = TRUE;

CREATE TRIGGER trg_services_updated_at
    BEFORE UPDATE ON services
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TABLE bookings (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id        UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    service_id     UUID NOT NULL REFERENCES services(id) ON DELETE RESTRICT,
    booking_date   DATE NOT NULL,
    start_time     TIME NOT NULL,
    end_time       TIME NOT NULL,
    price_snapshot NUMERIC(10, 2) NOT NULL,
    notes          TEXT,
    status         booking_status NOT NULL DEFAULT 'PENDING',
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_bookings_time_order   CHECK (end_time > start_time),
    CONSTRAINT chk_bookings_price_nonneg CHECK (price_snapshot >= 0),
    CONSTRAINT excl_bookings_no_overlap
        EXCLUDE USING gist (
            service_id WITH =,
            tsrange(booking_date + start_time, booking_date + end_time, '[)') WITH &&
        )
        WHERE (status <> 'CANCELLED')
);

CREATE INDEX idx_bookings_user_date ON bookings (user_id, booking_date DESC, start_time DESC);
CREATE INDEX idx_bookings_service_date_status ON bookings (service_id, booking_date, status);

CREATE TRIGGER trg_bookings_updated_at
    BEFORE UPDATE ON bookings
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

---

### 8. Design Assumptions

1. **Single exclusive resource per service:** Each active service represents one bookable resource/slot stream at a time (hence `service_id WITH =` in the overlap constraint). Multi-staff capacity is intentionally out of scope for this phase.
2. **Same-day, single-timezone scheduling:** Bookings occur on a single calendar day (`end_time > start_time`) within the business's operating timezone. Multi-timezone or overnight spans would later replace `booking_date + start_time / end_time` with `TIMESTAMPTZ` pairs.
3. **Single currency:** `NUMERIC(10, 2)` assumes one currency across the platform; multi-currency support would later add an ISO-4217 `currency CHAR(3)` column alongside `price` and `price_snapshot`.
4. **End time calculation:** `end_time` is derived or validated on booking creation from `start_time + services.duration_minutes` and stored explicitly on `bookings` so later edits to `services.duration_minutes` do not shift existing appointments.
5. **Email normalization:** The application layer strips whitespace and lowercases `email` before persistence, reinforced by `chk_users_email_lowercase` and `uq_users_email_lower`.
6. **Status transitions:** Valid booking state transitions (`PENDING -> CONFIRMED -> IN_PROGRESS -> COMPLETED`, and cancellation rules) and ownership checks (`CUSTOMER` vs `ADMIN`) are enforced in the application/service layer.

---

### 9. Requirements Verification Checklist

- [x] Normalized 3-table schema (`users`, `services`, `bookings`) with no unnecessary entities.
- [x] Roles restricted to `CUSTOMER` and `ADMIN`.
- [x] Booking statuses cover `PENDING`, `CONFIRMED`, `IN_PROGRESS`, `COMPLETED`, and `CANCELLED`.
- [x] Monetary fields use `NUMERIC(10, 2)` (no floating-point types).
- [x] Historical booking prices preserved via `bookings.price_snapshot`.
- [x] Deactivated services (`is_active = FALSE`) preserve historical bookings via `ON DELETE RESTRICT`.
- [x] Concurrent overlapping bookings prevented atomically via `btree_gist` exclusion constraint.
- [x] Audit timestamps (`created_at`, `updated_at`) included on all tables.
- [x] No SQLAlchemy models or Alembic migrations created yet (deferred to Part 3).


---

## Part 3 — Backend Architecture

### 1. Directory Structure & Folder Responsibilities

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app factory, middleware, exception handlers, router mount
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py              # Reusable FastAPI Depends providers (SettingsDep, DBSession, PaginationDep)
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py        # Aggregates all /api/v1 feature routers
│   │       └── routes/
│   │           ├── __init__.py
│   │           └── health.py    # Versioned /api/v1/health endpoint
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py            # Cached Pydantic BaseSettings & environment configuration
│   │   ├── exceptions.py        # AppException hierarchy & global FastAPI error handlers
│   │   └── security.py          # Security boundary (reserved for auth/JWT/password hashing)
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base.py              # SQLAlchemy DeclarativeBase + PostgreSQL naming conventions
│   │   └── session.py           # Engine, SessionLocal factory, and get_db() generator
│   ├── models/
│   │   └── __init__.py          # Package boundary for SQLAlchemy entity models (next part)
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── common.py            # Shared Pydantic response, error, and pagination schemas
│   └── services/
│       └── __init__.py          # Package boundary for domain business logic services
└── tests/
    ├── __init__.py
    └── test_health.py           # Startup, API versioning, routing, DI, and error envelope tests
```

| Package / File | Responsibility | What Must NOT Live Here |
| :--- | :--- | :--- |
| `app/main.py` | Application factory (`create_app()`), CORS middleware, exception handler registration, root probes, mounting `api_router` under `/api/v1`. | Business logic, SQL queries, or individual feature route implementations. |
| `app/api/deps.py` | Shared `Annotated[..., Depends(...)]` aliases (`SettingsDep`, `DBSession`, `PaginationDep`). | Direct DB queries or business rules. |
| `app/api/v1/` | HTTP transport layer: request parsing, status codes, response serialization, and delegating to services. | SQLAlchemy transactions, password hashing, or domain state transitions. |
| `app/core/` | Cross-cutting configuration (`config.py`), error hierarchy & handlers (`exceptions.py`), and security primitives boundary (`security.py`). | Imports from `db/`, `models/`, `schemas/`, `services/`, or `api/`. |
| `app/db/` | SQLAlchemy `Base` metadata (`base.py` with PostgreSQL constraint naming conventions), `engine`, `SessionLocal`, and `get_db()` lifecycle (`session.py`). | Domain models or feature queries. |
| `app/models/` | SQLAlchemy ORM table definitions (`User`, `Service`, `Booking` in the next part). | Pydantic validation schemas or HTTP exceptions. |
| `app/schemas/` | Pydantic request/response contracts and shared envelopes (`HealthResponse`, `MessageResponse`, `ErrorResponse`, `PaginationParams`). | SQLAlchemy sessions or route handlers. |
| `app/services/` | Domain use cases, transaction boundaries, ownership checks, and business rules. | `FastAPI` `Request`/`Response` objects or HTTP routing. |
| `tests/` | Automated `TestClient` and unit/integration tests covering routing, DI, and error contracts. | Production runtime config mutations without `dependency_overrides`. |

---

### 2. Dependency Flow & Circular Import Prevention

Imports follow a strict **directed acyclic graph (DAG)** from outer transport layers inward toward `core` and `db`:

```mermaid
flowchart TD
    MAIN["app.main"] --> API_V1["app.api.v1.router"]
    MAIN --> CORE["app.core (config, exceptions)"]
    API_V1 --> ROUTES["app.api.v1.routes.*"]
    ROUTES --> DEPS["app.api.deps"]
    ROUTES --> SCHEMAS["app.schemas.*"]
    ROUTES --> SERVICES["app.services.*"]
    DEPS --> CORE
    DEPS --> DB["app.db.session"]
    DEPS --> SCHEMAS
    SERVICES --> CORE
    SERVICES --> MODELS["app.models.*"]
    SERVICES --> SCHEMAS
    MODELS --> DB_BASE["app.db.base"]
    DB --> CORE
```

**Anti-circular-import rules:**
1. **`core/` is a leaf layer:** It depends only on standard library, Pydantic, and FastAPI/Starlette — never on `db`, `models`, `schemas`, `services`, or `api`.
2. **`db/base.py` is isolated from `db/session.py`:** `models/` imports `Base` from `app.db.base`, while `api/deps.py` imports `get_db` from `app.db.session`, keeping Alembic model discovery decoupled from engine initialization.
3. **`services/` never imports `api/`:** Services raise `AppException` subclasses (`NotFoundError`, `ConflictError`, `ForbiddenError`, etc.) defined in `app.core.exceptions` instead of `fastapi.HTTPException`, keeping business logic framework-agnostic and unit-testable.

---

### 3. API Versioning Strategy

- All feature endpoints live under `app/api/v1/routes/` and are aggregated in [`backend/app/api/v1/router.py`](backend/app/api/v1/router.py) as `api_router`.
- `create_app()` mounts `api_router` at `settings.api_v1_prefix` (`"/api/v1"`). Swagger UI, ReDoc, and the public OpenAPI schema route are disabled.
- Unversioned `/` and `/health` remain at the root purely as metadata/infrastructure health probes, while versioned clients target `/api/v1/...`.
- Future breaking API revisions (`v2`) can coexist cleanly under `app/api/v2/` without altering `services/` or `models/`.

---

### 4. Dependency Injection & Endpoint / Business-Logic Separation

- **Configuration (`SettingsDep`):** `get_settings()` in `app/core/config.py` uses `@lru_cache`, allowing FastAPI `app.dependency_overrides[get_settings]` in tests while avoiding repeated `.env` parsing in production.
- **Database Session (`DBSession`):** `get_db()` yields one SQLAlchemy `Session` per request and guarantees cleanup in `finally: db.close()`. Route handlers inject `db: DBSession` and pass it into service functions.
- **Pagination (`PaginationDep`):** `get_pagination_params()` centralizes `limit` (`1..100`, default `20`) and `offset` (`>= 0`) validation across future list endpoints.
- **Thin Routes / Rich Services:** Route handlers validate HTTP input via Pydantic schemas, invoke a service function with `(db, ...)`, and return a response schema. Business rules and transaction commits/rollbacks stay inside `app/services/`.

---

### 5. Consistent Response & Error-Handling Strategy

All errors—domain exceptions, Pydantic validation errors, HTTP 404/405 errors, and unexpected 500 errors—are normalized by `register_exception_handlers()` in [`backend/app/core/exceptions.py`](backend/app/core/exceptions.py) into the single `ErrorResponse` envelope defined in [`backend/app/schemas/common.py`](backend/app/schemas/common.py):

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Resource not found",
    "details": null
  }
}
```

- **`AppException` hierarchy:** `BadRequestError` (`400`), `UnauthorizedError` (`401`), `ForbiddenError` (`403`), `NotFoundError` (`404`), `ConflictError` (`409`), and `ServiceUnavailableError` (`503`).
- **`RequestValidationError` (`422`):** Returns `code: "VALIDATION_ERROR"` with `jsonable_encoder(exc.errors())` in `details`.
- **`StarletteHTTPException`:** Maps framework HTTP errors (e.g., unknown route `404`) to `code: "HTTP_<status>"`.
- **Unhandled `Exception` (`500`):** Logs the traceback server-side and returns a generic `"INTERNAL_SERVER_ERROR"` payload without leaking internal details.

---

### 6. Important Design Decisions

1. **Application Factory (`create_app()`):** Wrapping app instantiation in `create_app()` allows clean configuration, middleware wiring, and isolated test instantiation while exporting `app = create_app()` for Uvicorn (`uvicorn app.main:app`).
2. **PostgreSQL Naming Convention in `db/base.py`:** `POSTGRES_NAMING_CONVENTION` on `Base.metadata` guarantees deterministic names for indexes, unique constraints, check constraints, foreign keys, and primary keys ahead of SQLAlchemy modeling and Alembic migrations.
3. **No Premature Repositories or Abstract Base Services:** Services operate directly on SQLAlchemy `Session` and ORM entities once modeled, avoiding redundant repository boilerplate for a 3-entity system.
4. **Deferred Feature Logic:** Authentication (`security.py`), ORM entities (`models/`), CRUD endpoints, and booking conflict logic are intentionally deferred to their dedicated parts.

---

## Part 4 — Configuration and Database Connection

### 1. Centralized Configuration & Secret Protection

Application settings are centralized in [`backend/app/core/config.py`](backend/app/core/config.py) using `pydantic-settings` (`BaseSettings`) and cached via `@lru_cache` (`get_settings()`):

- **Zero Hardcoded Database Credentials:** `database_url`, `postgres_user`, and `postgres_password` all default to `None`. Database access must be provided explicitly via environment variables or `backend/.env`.
- **Sensitive Value Protection (`SecretStr` & Redaction):**
  - `secret_key`, `database_url`, and `postgres_password` are typed as Pydantic `SecretStr`, preventing accidental plaintext disclosure in `repr()`, `str()`, or settings dumps.
  - `settings.safe_database_url` renders the SQLAlchemy URL using `URL.render_as_string(hide_password=True)` (e.g., `postgresql+psycopg://user:***@localhost:5432/serviceshub`).
  - `redact_database_url()` masks embedded credentials in error strings before server-side logging in [`backend/app/db/session.py`](backend/app/db/session.py) and [`backend/app/core/exceptions.py`](backend/app/core/exceptions.py).
- **Production Safety Validation:** When `ENVIRONMENT=production`, `Settings` enforces that database configuration is present, `DEBUG=false`, and `SECRET_KEY` is at least 32 characters and not the development placeholder.

---

### 2. Database URL Management

`Settings.build_database_url()` resolves a SQLAlchemy `URL` object using two supported modes:

1. **`DATABASE_URL` (takes precedence):**
   - Accepts `postgresql+psycopg://...`, `postgresql://...`, or `postgres://...`, normalizing legacy `postgres://` and `postgresql://` schemes to `postgresql+psycopg://` for `psycopg` v3.
   - Validates host and database presence, and applies `POSTGRES_SSLMODE` if not already set in the URL query string.
   - `sqlite` URLs are permitted only when `ENVIRONMENT=test` for isolated in-memory unit testing.
2. **Component Variables (fallback when `DATABASE_URL` is unset):**
   - Uses `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and optional `POSTGRES_SSLMODE` via `sqlalchemy.engine.URL.create(...)`, safely handling special characters in passwords.

---

### 3. Database Connection Architecture & Pooling

Implemented in [`backend/app/db/session.py`](backend/app/db/session.py) and exported via [`backend/app/db/__init__.py`](backend/app/db/__init__.py):

- **Single Shared Engine (`get_engine()`):**
  - Protected by a thread lock (`_engine_lock`) so the application creates **one** `Engine` and connection pool rather than creating an engine per request.
  - Lazily initialized on first database use (or during FastAPI startup `lifespan` when configured), allowing non-database routes and unit tests to load without requiring `.env`.
  - Cleanly disposed on application shutdown via `dispose_engine()` in [`backend/app/main.py`](backend/app/main.py).
- **PostgreSQL Connection Pool Settings:**
  - `pool_size` (`DB_POOL_SIZE`, default `5`)
  - `max_overflow` (`DB_MAX_OVERFLOW`, default `10`)
  - `pool_timeout` (`DB_POOL_TIMEOUT`, default `30`s)
  - `pool_recycle` (`DB_POOL_RECYCLE`, default `1800`s)
  - `pool_pre_ping` (`DB_POOL_PRE_PING`, default `True`)
  - `pool_use_lifo=True`
  - `connect_args`: `connect_timeout` (`DB_CONNECT_TIMEOUT`, default `5`s) and `application_name` (`APP_NAME`)
- **Session Factory & Request Lifecycle (`get_db` / `DBSession`):**
  - `get_session_factory()` binds a single `sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False)` to the shared engine.
  - `get_db()` yields a request-scoped `Session`, calls `db.rollback()` if an exception propagates, and always calls `db.close()` in `finally` to return the connection to the pool.
  - `session_scope()` provides a transactional context manager (`commit` / `rollback` / `close`) for scripts and background tasks.
- **Database Connectivity Check (`check_db_connection` & `GET /api/v1/health/db`):**
  - Executes `SELECT 1` through the SQLAlchemy session.
  - Returns `200 OK` (`DatabaseHealthResponse`) when connected.
  - Translates missing config (`DatabaseConfigurationError`) and `SQLAlchemyError` (`DatabaseConnectionError`) into sanitized `503 Service Unavailable` (`SERVICE_UNAVAILABLE`) responses without leaking credentials, host details, or tracebacks.

---

### 4. Environment Variables Reference

Defined in [`backend/.env.example`](backend/.env.example):

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `APP_NAME` | `"Serviceshub API"` | Application title and PostgreSQL `application_name` |
| `APP_VERSION` | `"0.1.0"` | API semantic version |
| `API_V1_PREFIX` | `"/api/v1"` | Versioned router prefix |
| `ENVIRONMENT` | `"development"` | Runtime environment (`development`, `test`, `staging`, `production`) |
| `DEBUG` | `true` | FastAPI debug flag (must be `false` in `production`) |
| `FRONTEND_URL` | `"http://localhost:3000"` | Allowed CORS origin |
| `SECRET_KEY` | dev placeholder | Secret key (`SecretStr`; >= 32 non-placeholder chars required in `production`) |
| `DATABASE_URL` | `None` | Full PostgreSQL SQLAlchemy URL (takes precedence over `POSTGRES_*`) |
| `POSTGRES_HOST` | `"localhost"` | PostgreSQL host (used when `DATABASE_URL` is unset) |
| `POSTGRES_PORT` | `5432` | PostgreSQL port |
| `POSTGRES_DB` | `"serviceshub"` | Target database name |
| `POSTGRES_USER` | `None` | Database username (no default credential) |
| `POSTGRES_PASSWORD` | `None` | Database password (`SecretStr`, no default credential) |
| `POSTGRES_SSLMODE` | `None` | Optional PostgreSQL SSL mode (`disable` .. `verify-full`) |
| `DB_POOL_SIZE` | `5` | Persistent connections in SQLAlchemy pool |
| `DB_MAX_OVERFLOW` | `10` | Maximum burst overflow connections |
| `DB_POOL_TIMEOUT` | `30` | Pool checkout wait timeout (seconds) |
| `DB_POOL_RECYCLE` | `1800` | Maximum connection age before recycle (seconds) |
| `DB_POOL_PRE_PING` | `true` | Validate pooled connections before checkout |
| `DB_CONNECT_TIMEOUT` | `5` | `psycopg` TCP connect timeout (seconds) |
| `DB_ECHO` | `false` | SQLAlchemy SQL logging flag |

---

### 5. Local Setup & Run Commands

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
# Edit backend\.env with your local PostgreSQL credentials and SECRET_KEY

# Run the FastAPI server
.\.venv\Scripts\uvicorn.exe app.main:app --reload

# Run automated tests
.\.venv\Scripts\pytest.exe -v
```

---

### 6. Verification & Test Results

- **Installed Driver & ORM:** Verified `sqlalchemy==2.1.9` and `psycopg==3.3.9` in `backend\.venv`.
- **Automated Test Suite (`backend\.venv\Scripts\pytest.exe -v`):** **19 passed** (`tests/test_health.py` + `tests/test_config_and_db.py`):
  - Verified zero hardcoded database credentials in `Settings`.
  - Verified `DATABASE_URL` normalization (`postgresql://` -> `postgresql+psycopg://`), `POSTGRES_*` URL assembly, validation errors, `SecretStr` masking, and `redact_database_url()`.
  - Verified PostgreSQL engine pool parameters, singleton engine/session-factory reuse across requests, and `dispose_engine()`.
  - Verified `get_db()` and `session_scope()` session creation, `SELECT 1` execution (using ephemeral SQLite in `test` mode), rollback on exception, and `close()` cleanup.
  - Verified `GET /api/v1/health/db` returns `200 OK` when connected and sanitized `503 SERVICE_UNAVAILABLE` without exposing credentials in API responses or logs when unconfigured or failing.
- **Application Startup & Live Local PostgreSQL Check:**
  - Started `uvicorn app.main:app` on `127.0.0.1:8000` and verified `GET /` (`200`), `GET /health` (`200`), and `GET /api/v1/health/db` (`503` when `.env` is unconfigured).
  - Verified local PostgreSQL 17 service (`postgresql-x64-17`) is running and accepting connections on `localhost:5432` via `pg_isready`, and verified `psycopg` v3 attempted TCP connection to PostgreSQL 17 and cleanly mapped PostgreSQL `OperationalError` (`FATAL: password authentication failed`) to a sanitized `503 SERVICE_UNAVAILABLE` response with masked password in logs.
  - **Not verified:** Authenticated `SELECT 1` against a live provisioned `serviceshub` PostgreSQL database was not run because no local `.env` or PostgreSQL database credentials were present in the workspace environment. Once `backend/.env` is populated with valid local PostgreSQL credentials, `GET /api/v1/health/db` will verify authenticated live connectivity.

---

## Part 5 — SQLAlchemy Models

### Model Definitions

- `app.db.base.Base` remains the shared SQLAlchemy 2 declarative base and supplies deterministic PostgreSQL constraint names through its metadata naming convention.
- `User` (`users`) has UUID keys, normalized lowercase e-mail, a `UserRole` enum (`CUSTOMER`, `ADMIN`), soft-deactivation, timestamps, and `bookings` relationship.
- `Service` (`services`) has UUID keys, current `Numeric(10, 2)` price, duration, catalog lifecycle fields, timestamps, and `bookings` relationship.
- `Booking` (`bookings`) stores UUID foreign keys, date/time reservation fields, a `BookingStatus` enum, notes, timestamps, and a `Numeric(10, 2)` `price_snapshot`. The snapshot is deliberately independent of `Service.price` and ORM updates that attempt to alter an already-persisted snapshot raise `ValueError`.

### Relationships, Integrity, and Deletion Policy

- `User.bookings` and `Service.bookings` are one-to-many; `Booking.user` and `Booking.service` are required many-to-one relationships.
- `bookings.user_id` and `bookings.service_id` use non-null foreign keys with `ON DELETE RESTRICT`. Relationships use `passive_deletes=True`, so the database remains the authority and a delete cannot silently remove booking history.
- Check constraints enforce non-blank user/service names, lowercase e-mail, slug format, non-negative prices, valid service duration, chronological booking times, and non-negative price snapshots.
- PostgreSQL-native enum types are named `user_role` and `booking_status`; Python `str` enums keep domain values explicit and serialization-friendly.
- The PostgreSQL partial GiST exclusion constraint `excl_bookings_no_overlap` prevents overlapping non-cancelled reservations for a service. Deployments must ensure the migration creates the required `btree_gist` extension before this constraint.

### Indexes

- `uq_users_email_lower`: unique expression index on `lower(email)`, preventing duplicate user emails regardless of case.
- `idx_users_role_active`: partial active-user role index.
- `uq_services_slug` and `idx_services_active_name`: catalog lookup/listing indexes.
- `idx_bookings_user_date` (`user_id`, descending booking date/time) supports efficient booking-owner history queries.
- `idx_bookings_service_date_status` supports service availability and schedule filters.

### Verification Results

- Added `backend/tests/test_models.py` covering table registration, mapper relationships, restrictive foreign keys, required indexes, decimal precision, enum mapping, check constraints, PostgreSQL exclusion-constraint DDL, e-mail normalization, and booking snapshot representation.
- Ran `backend/.venv/Scripts/python.exe -m pytest tests/test_models.py tests/test_config_and_db.py tests/test_health.py`: **23 passed**. The suite emitted only existing third-party pytest-asyncio/FastAPI deprecation warnings.

---

## Part 6 — Alembic Database Migrations

### Configuration

- Alembic is initialized under `backend/alembic/`; `backend/alembic.ini` contains no connection string or credentials.
- `alembic/env.py` imports `app.models` before setting `target_metadata = Base.metadata`, ensuring all three ORM tables participate in metadata inspection and future autogeneration.
- Migration connections use `Settings.require_database_url()`. The URL is supplied solely by `DATABASE_URL` or `POSTGRES_*` environment variables (including the ignored `backend/.env`), with the same validation and driver normalization as the application.
- Offline rendering uses the same settings source but does not create a connection. Online migrations use `NullPool`, avoiding application connection-pool state in command-line migration runs.

### Initial Revision Review

- [`backend/alembic/versions/c7a4e1f09b32_initial_serviceshub_schema.py`](backend/alembic/versions/c7a4e1f09b32_initial_serviceshub_schema.py) is the initial revision (`c7a4e1f09b32`). It was reviewed against the registered SQLAlchemy metadata before use.
- It creates `btree_gist`, PostgreSQL enum types, `users`, `services`, and `bookings`; all check constraints; restrictive foreign keys; expression, partial, and composite indexes; and the partial GiST exclusion constraint preventing overlapping non-cancelled bookings.
- The downgrade drops dependent indexes/tables before enum types. It is intentionally destructive and should be limited to approved disposable development environments.

### Migration Commands

Run from `backend` after configuring valid development credentials in the ignored `.env` file or shell environment:

```powershell
# Create a reviewed migration after model changes (requires an accessible database at head)
.\.venv\Scripts\alembic.exe revision --autogenerate -m "describe change"

# Apply all pending revisions
.\.venv\Scripts\alembic.exe upgrade head

# Inspect the database's applied revision and the repository history
.\.venv\Scripts\alembic.exe current
.\.venv\Scripts\alembic.exe history --verbose

# Render SQL without connecting or changing a database
.\.venv\Scripts\alembic.exe upgrade head --sql

# Revert one revision only in an approved disposable development environment
.\.venv\Scripts\alembic.exe downgrade -1
```

### Verification Results

- Offline PostgreSQL rendering of `alembic upgrade head --sql` succeeded. The reviewed SQL includes exactly one creation each of `user_role` and `booking_status`, all three tables, both restrictive booking foreign keys, all expected indexes, and `excl_bookings_no_overlap`.
- `alembic history --verbose` reports one head: `c7a4e1f09b32` with base parent.
- Added `backend/tests/test_alembic.py`; it verifies the credential-free configuration, single revision head, and presence of PostgreSQL integrity safeguards in the initial revision.
- **Live apply/current/schema inspection not run:** no `backend/.env` or valid development database credentials are available in this workspace. No development or production database was changed. Once configured, run `alembic upgrade head`, `alembic current`, and a PostgreSQL catalog inspection to complete live verification.

---

## Part 7 — Authentication and JWT

### Authentication Flow and Endpoints

| Endpoint | Purpose | Authentication |
| :--- | :--- | :--- |
| `POST /api/v1/auth/register` | Creates a `CUSTOMER` account. | Public |
| `POST /api/v1/auth/login` | Verifies credentials and returns a short-lived access token. | Public |
| `GET /api/v1/auth/me` | Returns the active user resolved from the token subject. | `Authorization: Bearer <access-token>` |

- Registration accepts only full name, e-mail, and password. The request schema rejects extra fields, so a public caller cannot self-assign `ADMIN`; the service always persists `UserRole.CUSTOMER`.
- User response schemas are deliberately separate from the ORM model and never include `hashed_password`.
- Login returns the same `401 Invalid email or password` response for unknown e-mail, inactive accounts, and wrong passwords, reducing account-enumeration signals. Invalid, malformed, expired, wrong-type, and missing tokens return `401 UNAUTHORIZED` with `WWW-Authenticate: Bearer`.
- `GET /auth/me` never accepts a client-provided user ID. `get_current_user` validates the token, parses its UUID subject, loads the user from the database, and rejects missing or inactive users.

### Password and Token Security

- Passwords are hashed with `pwdlib`'s maintained recommended Argon2 configuration before persistence. Plaintext passwords are neither stored nor returned; authentication only verifies them against the stored hash.
- Access tokens are signed using PyJWT with a restricted `HS256` algorithm and include required `sub`, `iat`, `exp`, and `type=access` claims. Verification pins the algorithm, requires claims, checks expiry/signature, validates token type, and requires a UUID subject.
- `SECRET_KEY`, `JWT_ALGORITHM`, and `ACCESS_TOKEN_EXPIRE_MINUTES` are configuration values. `SECRET_KEY` is a `SecretStr`; production already requires a non-placeholder value of at least 32 characters. Default token life is 30 minutes (configurable from 1 to 1,440 minutes).
- The selected transport is an `Authorization: Bearer` request header. Tokens are not set in cookies, so this implementation does not rely on browser cookie/CSRF controls. Browser clients should keep the short-lived token only in memory and must not place it in insecure persistent browser storage. Login responses include `Cache-Control: no-store`.
- Passwords and tokens are not logged by the implementation. The API uses generic credential errors and does not expose JWT decode failures.

### Verification Results

- Added `backend/tests/test_auth.py` with isolated in-memory database coverage for successful registration, Argon2 persistence, duplicate registration, blocked `ADMIN` self-assignment, successful login, incorrect/unknown credential behavior, missing token, malformed token, expired token, and the current-user endpoint.
- Ran `backend/.venv/Scripts/python.exe -m pytest tests`: **28 passed** (including the 3 authentication tests). The only output was an existing third-party FastAPI TestClient deprecation warning.

---

## Part 8 — Role-Based Access Control

### Architecture and Permissions

- `UserRole` is the single central role definition: `CUSTOMER` and `ADMIN`. Roles are persisted on `User`, not accepted from bearer-token claims or frontend input.
- Authentication (`get_current_user`) validates the bearer token then reloads the active user from the database. Authorization runs only afterwards, using that database-backed user; a valid token therefore does not itself grant administrative access.
- `require_roles(...)` is a reusable dependency factory. `require_admin` and its `AdminUser` annotation are the standard guard for future catalog and cross-customer booking administration routes. A customer receives `403 FORBIDDEN` rather than access to an admin operation.
- Every customer-facing operation should require `CurrentUser`; this already protects `GET /api/v1/auth/me`.
- `require_booking_access(current_user, booking)` permits an `ADMIN` or the booking's `user_id` owner and rejects every other customer with `403`. Booking routes must load the booking server-side and apply this helper—client-submitted owner IDs are never trusted.
- No profile update endpoint exists in this phase. Registration rejects extra fields and fixes public users to `CUSTOMER`; no normal flow can modify roles. Administrative endpoints have not yet been introduced, so no speculative CRUD routes were added solely for RBAC testing.

### Applying Guards in Later Routes

```python
@router.delete("/services/{service_id}")
def remove_service(admin: AdminUser) -> None:
    # Only a verified database-backed ADMIN reaches this handler.
    ...

@router.get("/bookings/{booking_id}")
def read_booking(current_user: CurrentUser, booking: Booking) -> Booking:
    return require_booking_access(current_user, booking)
```

### Verification Results

- Added `backend/tests/test_rbac.py` covering customer and admin role checks, an empty-role guard configuration, booking-owner access, admin cross-customer access, and rejection of another customer.
- Existing authentication tests cover anonymous access to `GET /api/v1/auth/me` (`401`) and customer access with a verified bearer token (`200`).
- Ran `backend/.venv/Scripts/python.exe -m pytest tests`: **30 passed**, including all RBAC and authentication tests. The only output was an existing third-party FastAPI TestClient deprecation warning.

---

## Part 9 — Service Management APIs

### Endpoints

| Endpoint | Access | Behavior |
| :--- | :--- | :--- |
| `GET /api/v1/services` | Public | Lists active services with `limit`, `offset`, and optional case-insensitive `search`. |
| `GET /api/v1/services/{service_id}` | Public | Returns an active service; inactive or absent services return `404`. |
| `POST /api/v1/services` | ADMIN | Creates a service. |
| `PATCH /api/v1/services/{service_id}` | ADMIN | Updates supplied catalog fields, including activation state. |
| `DELETE /api/v1/services/{service_id}` | ADMIN | Soft-deactivates the service and returns it; no booking history is deleted. |

### Validation and Authorization

- `ServiceCreate` and `ServiceUpdate` reject unknown fields, blank names/slugs, malformed slugs, negative prices, more than two decimal places, and durations outside 1–1,440 minutes. Updates require at least one field.
- Prices use `Decimal` schema values and map to the existing `NUMERIC(10,2)` model field.
- Duplicate slugs are mapped to `409 CONFLICT`; absent services are `404 NOT_FOUND`.
- Public browsing is deliberately restricted to `is_active = TRUE`. All writes use `AdminUser`, so a verified customer token still results in `403 FORBIDDEN` and anonymous writes are rejected during authentication.
- Soft deactivation is the agreed deletion strategy because bookings retain a required foreign key to their original service and preserve their historical price snapshot.

### Example Requests

```json
POST /api/v1/services
{
  "name": "Standard Cleaning",
  "slug": "standard-cleaning",
  "description": "A 60-minute standard clean.",
  "price": "49.99",
  "duration_minutes": 60
}
```

```json
PATCH /api/v1/services/{service_id}
{
  "price": "54.99",
  "is_active": true
}
```

### Verification Results

- Added `backend/tests/test_service_schemas.py` and `backend/tests/test_service_domain.py` with valid catalog input; invalid name, slug, price, decimal precision, duration, and empty-update coverage; missing/inactive retrieval behavior; updates; and soft deactivation.
- RBAC tests verify `ADMIN` authorization and customer rejection; the service routes consume that same `AdminUser` dependency.
- Ran `backend/.venv/Scripts/python.exe -m pytest tests`: **39 passed**, including service validation/domain, RBAC, authentication, migration, model, configuration, and health coverage. The only output was an existing third-party FastAPI TestClient deprecation warning.

---

## Part 10 — Booking Creation and Business Logic

### Endpoint

`POST /api/v1/bookings` requires a verified `CUSTOMER` bearer token and accepts only `service_id`, `booking_date`, `start_time`, and optional `notes`. The response exposes the created booking safely.

### Creation Flow and Validation

1. `CustomerUser` is resolved from the JWT and database; the request cannot nominate an owner.
2. The service is loaded server-side and must exist and be active.
3. `booking_date` must be today or later. The server derives `end_time` from `start_time + services.duration_minutes`; bookings that would cross midnight are rejected under the approved same-day scheduling model.
4. The server copies the current `Service.price` to `Booking.price_snapshot`, assigns the verified customer ID, and fixes status to `PENDING`. The request schema rejects any attempted user ID, price, end time, or status field.
5. The insert and commit occur in one transaction. On failure the session rolls back.

### Concurrency Protection

A conflict is any overlap of non-cancelled `[start_time, end_time)` intervals for the same service on the same booking date. The application does not rely on a pre-insert availability `SELECT`: PostgreSQL's `excl_bookings_no_overlap` GiST exclusion constraint is the final atomic authority. PostgreSQL error `23P01` is caught after the attempted insert, rolled back, and returned as `409 CONFLICT`. Back-to-back appointments are allowed by the half-open interval rule.

### Verification Results

- Added `backend/tests/test_booking_creation.py` covering valid server-owned booking creation, price snapshot/end-time calculation, initial status, missing service, inactive service, past dates, overnight scheduling, and simulated PostgreSQL exclusion conflicts with rollback.
- Ran `backend/.venv/Scripts/python.exe -m pytest tests`: **42 passed**, including booking workflow, service, RBAC, authentication, migration, model, configuration, and health coverage. The only output was an existing third-party FastAPI TestClient deprecation warning.

---

## Part 11 — Booking Lifecycle and Cancellation

### Transition Matrix

| Current | Allowed targets |
| :--- | :--- |
| `PENDING` | `CONFIRMED`, `CANCELLED` |
| `CONFIRMED` | `IN_PROGRESS`, `CANCELLED` |
| `IN_PROGRESS` | `COMPLETED` |
| `COMPLETED` | None |
| `CANCELLED` | None |

`validate_status_transition()` is the single enforcement point. It rejects no-op, backward, skipped, and terminal-state transitions.

### Endpoints and Rules

- `PATCH /api/v1/bookings/{booking_id}/status` requires `ADMIN` and accepts a target status; the centralized matrix decides validity.
- `POST /api/v1/bookings/{booking_id}/cancel` requires the verified booking `CUSTOMER`. Only the booking owner may cancel, and only while `PENDING` or `CONFIRMED`.
- `IN_PROGRESS`, `COMPLETED`, and `CANCELLED` bookings cannot be customer-cancelled. Completed and cancelled bookings are terminal for all transitions.
- Each update selects the booking with `FOR UPDATE` before validating and committing. PostgreSQL row locking serializes simultaneous lifecycle writes so the second transaction evaluates the fresh status rather than overwriting a concurrent change.

### Verification Results

- Added `backend/tests/test_booking_lifecycle.py`, covering every declared allowed/disallowed transition, terminal states, customer ownership, authorized cancellation, and prohibited cancellation states.
- Ran booking lifecycle tests: **3 passed**. Full-suite verification remains available through `backend/.venv/Scripts/python.exe -m pytest tests`.
