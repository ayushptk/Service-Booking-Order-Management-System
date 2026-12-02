# Serviceshub Backend (FastAPI)

## Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

## Run Development Server

```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

- API: http://127.0.0.1:8000
- Interactive Docs (Swagger UI): http://127.0.0.1:8000/docs
- Health Check: http://127.0.0.1:8000/health

## Run Tests

```powershell
cd backend
.\.venv\Scripts\pytest.exe
```
