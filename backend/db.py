from __future__ import annotations

import os
from collections.abc import AsyncGenerator
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


def _default_database_url() -> str:
    """Resolve SQLite path from repo layout, not process cwd (./market.db breaks when cwd differs)."""
    repo = Path(__file__).resolve().parents[1]
    for candidate in (
        repo
        / "docs"
        / "map"
        / "market_anomaly_project"
        / "mnt"
        / "user-data"
        / "outputs"
        / "market.db",
        repo / "market.db",
    ):
        if candidate.is_file():
            return f"sqlite+aiosqlite:///{candidate}"
    return f"sqlite+aiosqlite:///{repo / 'market.db'}"


DATABASE_URL = os.getenv("DATABASE_URL", _default_database_url())

engine = create_async_engine(DATABASE_URL, future=True)
SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session


async def fetch_price_rows(
    db: AsyncSession,
    ticker: str,
    from_date: str | None = None,
    to_date: str | None = None,
) -> list[dict]:
    query = """
    SELECT date, open, high, low, close, volume
    FROM prices
    WHERE ticker = :ticker
    """
    params: dict[str, object] = {"ticker": ticker}

    if from_date:
        query += " AND date >= :from_date"
        params["from_date"] = from_date
    if to_date:
        query += " AND date <= :to_date"
        params["to_date"] = to_date

    query += " ORDER BY date"
    result = await db.execute(text(query), params)
    return [dict(row._mapping) for row in result.fetchall()]
