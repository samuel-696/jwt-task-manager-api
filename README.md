# JWT Task Manager API

FastAPI + PostgreSQL (psycopg, raw SQL) with JWT access/refresh tokens and admin/user roles.
Tables `users` and `tasks` are created on first run.

## Setup

```powershell
pip install -r requirements.txt
psql -U postgres -c "CREATE DATABASE task_manager;"
```

and a `.env` file in the same directory:

```
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/task_manager
SECRET_KEY=a-long-random-string
```

## Run

```powershell
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs
