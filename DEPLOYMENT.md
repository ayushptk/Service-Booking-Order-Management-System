# ServiceHub deployment

## Local Docker

```powershell
Copy-Item .env.compose.example .env
# Set POSTGRES_PASSWORD and SECRET_KEY; never commit .env.
docker compose build
docker compose up -d
docker compose ps
docker compose logs -f db backend frontend
curl http://localhost:8000/health
curl http://localhost:8000/api/v1/health/db
```

The backend waits for PostgreSQL health, then runs `alembic upgrade head` before Uvicorn starts. `postgres_data` is a named volume: recreating containers does not erase data; `docker compose down -v` deliberately does.

Containers use the private `serviceshub` bridge network. The backend reaches PostgreSQL at `db:5432`; browsers must use the published host URL (`http://localhost:8000/api/v1`), not Docker's internal `backend` hostname.

## Production

- **Vercel:** deploy `frontend`; set build-time `NEXT_PUBLIC_API_BASE_URL=https://<render-api>/api/v1`.
- **Render:** deploy `backend` with start command `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- **Managed PostgreSQL:** set Render `DATABASE_URL` to the managed PostgreSQL URL; never deploy the Compose database to production.
- Set `ENVIRONMENT=production`, `DEBUG=false`, a unique 32+ character `SECRET_KEY`, `FRONTEND_URL=https://<vercel-app>`, and a restrictive database TLS URL. Do not set credentials in Git, Dockerfiles, Vercel client variables, or logs.
- CORS must permit only the Vercel origin. The current bearer-token design uses in-memory tokens; if moving to cookie sessions, use `HttpOnly`, `Secure`, `SameSite`, CSRF tokens, and `allow_credentials` with an exact origin.

## Verification and troubleshooting

```powershell
docker compose exec backend alembic current
docker compose exec backend python -c "from app.db.session import check_db_connection; check_db_connection()"
docker compose logs --tail=200 backend
```

Expected: all services are healthy, `alembic current` reports the head revision, and both health endpoints return `200`. These commands must be run against your configured environment; this repository does not claim a deployment succeeded until they do.
