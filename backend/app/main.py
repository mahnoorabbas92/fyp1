"""Mathlytic API entry point."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import FRONTEND_ORIGIN
from app.db import engine
from app.routers import account, auth, dashboard, history, password_reset, problems

app = FastAPI(title="Mathlytic API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Session-Token"],
)

app.include_router(auth.router)
app.include_router(account.router)
app.include_router(dashboard.router)
app.include_router(password_reset.router)
app.include_router(problems.router)
app.include_router(history.router)


@app.get("/health")
def health():
    """Shows that the API is running and whether it can reach the database."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "unreachable"
    return {"status": "ok", "database": database}