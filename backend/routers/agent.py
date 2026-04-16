from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from fastapi import APIRouter

RUNS: dict[str, dict] = {}

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("/run")
async def run_agent(payload: dict | None = None):
    run_id = str(uuid4())
    RUNS[run_id] = {
        "status": "complete",
        "started_at": datetime.now(UTC).isoformat(),
        "progress": {"done": 1, "total": 1},
        "input": payload or {},
    }
    return {"run_id": run_id, "status": "started"}


@router.get("/status/{run_id}")
async def get_status(run_id: str):
    return RUNS.get(run_id, {"status": "failed", "progress": {"done": 0, "total": 1}})
