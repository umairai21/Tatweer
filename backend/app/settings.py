"""Environment settings. See backend/.env.example."""

from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()


def _db_url() -> str:
    url = os.getenv("DATABASE_URL", "sqlite:///./liwa.db")
    # Supabase / Render give postgres:// or postgresql://; use the psycopg 3 driver.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


DATABASE_URL = _db_url()
# Empty = team page disabled.
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
# Comma-separated list of allowed browser origins.
FRONTEND_ORIGINS = [
    o.strip()
    for o in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173").split(",")
    if o.strip()
]
