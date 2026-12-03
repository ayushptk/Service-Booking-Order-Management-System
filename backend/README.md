# Serviceshub Backend (FastAPI)

## Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend\.env` with your local PostgreSQL credentials (`DATABASE_URL` or `POSTGRES_*` variables) and a strong `SECRET_KEY`.

## Run Development Server

```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

- API: http://127.0.0.1:8000
- Swagger UI, ReDoc, and the public OpenAPI route are disabled.
- Health Check (Liveness): http://127.0.0.1:8000/health
- Versioned Health Check: http://127.0.0.1:8000/api/v1/health
- Database Connectivity Check: http://127.0.0.1:8000/api/v1/health/db

## Run Tests

```powershell
cd backend
.\.venv\Scripts\pytest.exe
```
