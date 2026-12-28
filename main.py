import os
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from pydantic import BaseModel

load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-key")

conn = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True, row_factory=dict_row)

conn.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY,
        username VARCHAR(50) UNIQUE NOT NULL,
        password VARCHAR(255) NOT NULL,
        role VARCHAR(20) NOT NULL,
        created_at TIMESTAMPTZ NOT NULL
    )
""")
conn.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id SERIAL PRIMARY KEY,
        title VARCHAR(200) NOT NULL,
        description TEXT NOT NULL,
        status VARCHAR(20) NOT NULL,
        owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        created_at TIMESTAMPTZ NOT NULL
    )
""")
conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_owner ON tasks(owner_id)")

app = FastAPI(title="JWT Task Manager API")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

TASK_QUERY = """
    SELECT t.id, t.title, t.description, t.status, u.username AS owner, t.created_at
    FROM tasks t JOIN users u ON u.id = t.owner_id
"""


class UserCreate(BaseModel):
    username: str
    password: str
    role: str = "user"


class TaskCreate(BaseModel):
    title: str
    description: str = ""
    status: str = "pending"


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None

def create_token(username, token_type, lifetime):
    data = {"sub": username, "type": token_type, "exp": datetime.now(timezone.utc) + lifetime}
    return jwt.encode(data, SECRET_KEY, algorithm="HS256")


def make_tokens(username):
    return {
        "access_token": create_token(username, "access", timedelta(minutes=15)),
        "refresh_token": create_token(username, "refresh", timedelta(days=7)),
        "token_type": "bearer",
    }


def read_token(token, token_type):
    try:
        data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except JWTError:
        raise HTTPException(401, "Invalid or expired token")
    if data.get("type") != token_type:
        raise HTTPException(401, "Invalid token type")
    return data["sub"]


def find_user(username):
    return conn.execute("SELECT * FROM users WHERE username = %s", (username,)).fetchone()


def current_user(token: str = Depends(oauth2_scheme)):
    user = find_user(read_token(token, "access"))
    if not user:
        raise HTTPException(401, "User not found")
    return user


def find_task(task_id, user):
    task = conn.execute(TASK_QUERY + " WHERE t.id = %s", (task_id,)).fetchone()
    if not task:
        raise HTTPException(404, "Task not found")
    if user["role"] != "admin" and task["owner"] != user["username"]:
        raise HTTPException(403, "Not authorized")
    return task

@app.post("/signup", status_code=201)
def signup(user: UserCreate):
    hashed = bcrypt.hashpw(user.password.encode(), bcrypt.gensalt()).decode()
    try:
        conn.execute(
            "INSERT INTO users (username, password, role, created_at) VALUES (%s, %s, %s, now())",
            (user.username, hashed, user.role),
        )
    except psycopg.errors.UniqueViolation:
        raise HTTPException(400, "Username already taken")
    return {"message": "User created successfully"}


@app.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends()):
    user = find_user(form.username)
    if not user or not bcrypt.checkpw(form.password.encode(), user["password"].encode()):
        raise HTTPException(401, "Incorrect username or password")
    return make_tokens(user["username"])


@app.post("/refresh")
def refresh(refresh_token: str):
    return make_tokens(read_token(refresh_token, "refresh"))

@app.post("/tasks", status_code=201)
def create_task(task: TaskCreate, user=Depends(current_user)):
    row = conn.execute(
        """INSERT INTO tasks (title, description, status, owner_id, created_at)
           VALUES (%s, %s, %s, %s, now()) RETURNING id""",
        (task.title, task.description, task.status, user["id"]),
    ).fetchone()
    return find_task(row["id"], user)


@app.get("/tasks")
def list_tasks(user=Depends(current_user)):
    if user["role"] == "admin":
        return conn.execute(TASK_QUERY + " ORDER BY t.id LIMIT 200").fetchall()
    return conn.execute(
        TASK_QUERY + " WHERE t.owner_id = %s ORDER BY t.id LIMIT 200", (user["id"],)
    ).fetchall()


@app.get("/tasks/{task_id}")
def get_task(task_id: int, user=Depends(current_user)):
    return find_task(task_id, user)


@app.put("/tasks/{task_id}")
def update_task(task_id: int, update: TaskUpdate, user=Depends(current_user)):
    find_task(task_id, user) 

    conn.execute(
        """UPDATE tasks SET title = COALESCE(%s, title),
                            description = COALESCE(%s, description),
                            status = COALESCE(%s, status)
           WHERE id = %s""",
        (update.title, update.description, update.status, task_id),
    )
    return find_task(task_id, user)


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, user=Depends(current_user)):
    find_task(task_id, user)
    conn.execute("DELETE FROM tasks WHERE id = %s", (task_id,))


@app.get("/admin/users")
def list_users(user=Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Admin access required")
    return conn.execute("SELECT username, role FROM users ORDER BY id").fetchall()


@app.get("/")
def root():
    return {"message": "JWT Task Manager API is running"}
