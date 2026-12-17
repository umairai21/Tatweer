"""Environment settings. See backend/.env.example."""

from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

# Values pasted into a hosting dashboard often keep a trailing space or line break,
# which breaks database links, passwords and keys. Settings never need them.
for _name, _value in list(os.environ.items()):
    if _value != _value.strip():
        os.environ[_name] = _value.strip()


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
if not DATABASE_URL.startswith("sqlite") and len(ADMIN_PASSWORD) < 12:
    # Online, a short password is easy to guess: keep the team page off instead.
    ADMIN_PASSWORD = ""
# Requests allowed per address per minute. Generous, because a farm office or an
# event venue can share one address.
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "300"))
# Header holding the real visitor address. Set only behind a proxy that overwrites it.
CLIENT_IP_HEADER = os.getenv("CLIENT_IP_HEADER", "")
# Second address for the weather service, tried when the first one refuses (see weather.py).
WEATHER_BACKUP_URL = os.getenv("WEATHER_BACKUP_URL", "")
# Farm data is deleted after this many days in which the farm records nothing.
RETENTION_DAYS = int(os.getenv("RETENTION_DAYS", "365"))
# Comma-separated list of allowed browser origins.
FRONTEND_ORIGINS = [
    o.strip()
    for o in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173").split(",")
    if o.strip()
]
# Photo ripeness checks cost money per call, so they are capped per UAE day.
RIPENESS_DAILY_PER_FARM = int(os.getenv("RIPENESS_DAILY_PER_FARM", "10"))
RIPENESS_DAILY_TOTAL = int(os.getenv("RIPENESS_DAILY_TOTAL", "100"))
