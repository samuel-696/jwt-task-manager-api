# JWT Task Manager API

A RESTful Task Management API built using **FastAPI** and **PostgreSQL**, featuring JWT-based authentication, access and refresh tokens, and role-based access control (Admin/User).

## Tech Stack

- **Backend:** FastAPI
- **Database:** PostgreSQL
- **Database Queries:** Raw SQL
- **Authentication:** JWT (Access & Refresh Tokens)
- **Authorization:** Role-Based Access Control

## Setup

### 1. Clone the repository

```powershell
git clone https://github.com/samuel-696/jwt-task-manager-api.git
cd jwt-task-manager-api
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure PostgreSQL

Create a PostgreSQL database named `task_manager`:

```powershell
psql -U postgres -c "CREATE DATABASE task_manager;"
```

Alternatively, create the database using pgAdmin or a PostgreSQL Docker container.

### 4. Configure environment variables

Copy the example environment file:

```powershell
copy .env.example .env
```

Update the `.env` file with your PostgreSQL credentials and a secure secret key:

```env
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/task_manager
SECRET_KEY=your-random-secret-key
```

Generate a secure secret key using:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Run the Application

```powershell
uvicorn main:app --reload
```

The API will be available at:

- **API Base URL:** http://127.0.0.1:8000
- **Swagger UI:** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc