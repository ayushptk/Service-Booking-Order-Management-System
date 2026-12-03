# ServiceHub

ServiceHub is a FastAPI, PostgreSQL, and Next.js service-booking application with JWT authentication, role-based access control, booking lifecycle controls, and a Docker-ready local stack.

## Architecture

```mermaid
flowchart LR
  Browser[Next.js frontend] -->|HTTPS / Bearer JWT| API[FastAPI API]
  API --> ORM[SQLAlchemy]
  ORM --> DB[(PostgreSQL)]
  API --> Alembic[Alembic migrations]
```

The frontend contains public, customer, and admin route groups. The backend follows API → services → SQLAlchemy models → PostgreSQL, with shared dependencies for authentication and RBAC. More detail is in [ARCHITECTURE.md](ARCHITECTURE.md), deployment instructions are in [DEPLOYMENT.md](DEPLOYMENT.md), and the evidence-based final review is in [REVIEW.md](REVIEW.md).

## Database relationships

```mermaid
erDiagram
  USERS ||--o{ BOOKINGS : owns
  SERVICES ||--o{ BOOKINGS : reserves
  USERS { uuid id PK string email UK string role }
  SERVICES { uuid id PK string slug UK numeric price int duration_minutes }
  BOOKINGS { uuid id PK uuid user_id FK uuid service_id FK date booking_date time start_time time end_time numeric price_snapshot string status }
```

Bookings use restrictive foreign keys to preserve audit history. A PostgreSQL GiST exclusion constraint prevents overlapping non-cancelled appointments per service.

## Local execution

```powershell
# Backend
cd backend
Copy-Item .env.example .env
# Configure DATABASE_URL and SECRET_KEY.
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload

# Frontend (separate terminal)
cd frontend
Copy-Item .env.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000`. The API documentation UI and public OpenAPI route are disabled.

## Environment guide

Backend: `DATABASE_URL`, `SECRET_KEY`, `FRONTEND_URL`, `ENVIRONMENT`, `DEBUG`, `ACCESS_TOKEN_EXPIRE_MINUTES`.
Frontend: `NEXT_PUBLIC_API_BASE_URL` only. Never use `NEXT_PUBLIC_` for secrets. Docker variables and production checklists are documented in [DEPLOYMENT.md](DEPLOYMENT.md).

## Testing

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests
cd ..\frontend
npm run build
```

The backend suite has been executed with 47 passing tests. The production frontend build has been executed successfully. Live PostgreSQL/Docker deployment verification requires a configured environment and is not implied by those results.

## Submission checklist

- [ ] Commit source, migrations, tests, `README.md`, `DOCUMENT.md`, and deployment files.
- [ ] Do not commit `.env`, `.env.local`, passwords, JWT secrets, `.venv`, `node_modules`, `.next`, or database dumps.
- [ ] Capture customer booking, admin catalog, test output, and Docker-health screenshots.
- [ ] Prepare non-production demo customer/admin accounts and remove/rotate them after evaluation.
- [ ] Verify deployed CORS origin, `DEBUG=false`, TLS database URL, migrations, health endpoints, and error monitoring.
