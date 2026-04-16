from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ..chart_builders import ChartBuilderFactory
from ..db import get_db
from ..findings import dismiss_finding, get_finding, list_findings, load_findings

router = APIRouter(prefix="/api/findings", tags=["findings"])


@router.get("")
async def get_findings(
    type: str | None = None,
    ticker: str | None = None,
    min_confidence: float | None = None,
):
    return list_findings(type, ticker, min_confidence)


@router.get("/meta")
async def get_findings_meta():
    data = load_findings()
    return {"coverage": data.get("coverage", {}), "meta": data.get("meta", {})}


@router.get("/{finding_id}")
async def get_finding_by_id(finding_id: str):
    finding = get_finding(finding_id)
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")
    return finding


@router.get("/{finding_id}/chartdata")
async def get_chart_data(finding_id: str, db: AsyncSession = Depends(get_db)):
    finding = get_finding(finding_id)
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")
    figure = await ChartBuilderFactory.for_type(finding["type"]).build(finding, db)
    return {"plotly_figure": json.loads(figure.to_json())}


@router.post("/{finding_id}/dismiss")
async def dismiss(finding_id: str):
    finding = dismiss_finding(finding_id)
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")
    return finding
