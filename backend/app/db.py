"""Database engine and session. Tables are created on startup (no migrations yet)."""

from __future__ import annotations

from typing import Iterator

from sqlmodel import Session, SQLModel, create_engine

from . import models  # noqa: F401  (registers tables)
from .settings import DATABASE_URL

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_connect_args, pool_pre_ping=True,
                       hide_parameters=True)  # keeps personal data out of error logs


def init_db(eng=None) -> None:
    SQLModel.metadata.create_all(eng or engine)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
