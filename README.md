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

The frontend contains public, customer, and admin route groups. The backend follows API → services → SQLAlchemy models → PostgreSQL, with shared dependencies for authentication and RBAC. More detail is in [ARCHITECTURE.md](ARCHITECTURE.md), and deployment instructions are in [DEPLOYMENT.md](DEPLOYMENT.md).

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

Run these checks against your own configured environment before release. The commands above do not verify a live PostgreSQL or hosted deployment by themselves.
