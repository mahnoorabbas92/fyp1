"""Settings read from the .env file."""
import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://mathlytic_user:your_password@localhost:5432/mathlytic")
JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-change-me")
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")

SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").replace(" ", "")
SMTP_FROM = os.getenv("SMTP_FROM", "").strip() or (f"Mathlytic (no-reply) <{SMTP_USER}>" if SMTP_USER else "")
SHARE_DAILY_LIMIT = int(os.getenv("SHARE_DAILY_LIMIT", "10"))
