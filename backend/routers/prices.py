from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import fetch_price_rows, get_db

router = APIRouter(prefix="/api", tags=["prices"])


@router.get("/prices")
async def get_prices(
    ticker: str,
    from_date: str | None = None,
    to_date: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    data = await fetch_price_rows(db, ticker, from_date, to_date)
    return {"ticker": ticker, "data": data}


@router.get("/prices/multi")
async def get_prices_multi(
    tickers: str = Query(..., description="Comma separated tickers"),
    from_date: str | None = None,
    to_date: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    result: dict[str, list[dict]] = {}
    for ticker in [t.strip() for t in tickers.split(",") if t.strip()]:
        result[ticker] = await fetch_price_rows(db, ticker, from_date, to_date)
    return result


@router.get("/stocks")
async def get_stocks(db: AsyncSession = Depends(get_db)):
    query = text("SELECT ticker, sector FROM stocks ORDER BY ticker")
    result = await db.execute(query)
    return [dict(row._mapping) for row in result.fetchall()]


@router.get("/stocks/sector/{sector}")
async def get_sector_stocks(sector: str, db: AsyncSession = Depends(get_db)):
    query = text("SELECT ticker FROM stocks WHERE sector = :sector ORDER BY ticker")
    result = await db.execute(query, {"sector": sector})
    return [row[0] for row in result.fetchall()]
