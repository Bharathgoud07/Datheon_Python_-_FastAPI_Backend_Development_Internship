"""Async SQLite engine and request-scoped database session dependency."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./bookstore.db")


def create_database_lifespan(database_url: str):
    """Create app-owned async database resources and initialize its tables."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        from models import Base

        engine = create_async_engine(database_url, echo=False)

        if database_url.startswith("sqlite"):
            # SQLite does not enforce foreign keys unless this is enabled.
            @event.listens_for(engine.sync_engine, "connect")
            def enable_sqlite_foreign_keys(
                dbapi_connection: Any, connection_record: Any
            ) -> None:
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        app.state.engine = engine
        app.state.session_maker = async_sessionmaker(
            bind=engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            yield
        finally:
            await engine.dispose()

    return lifespan


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    """Yield one async session for the request and always close it afterward."""
    session_maker: async_sessionmaker[AsyncSession] = request.app.state.session_maker
    async with session_maker() as session:
        yield session
