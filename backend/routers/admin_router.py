from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from ..admin_auth import require_support_admin
from .. import support_store

router = APIRouter(prefix="/api/admin", tags=["admin"])


class AdminTicketStatusIn(BaseModel):
    status: str = Field(..., min_length=2, max_length=64)


@router.get("/llm-usage/summary")
async def llm_usage_summary(x_admin_key: str | None = Header(default=None, alias="X-Admin-Key")):
    require_support_admin(x_admin_key)
    return await support_store.llm_usage_summary()


@router.get("/llm-usage/events")
async def llm_usage_events(
    x_admin_key: str | None = Header(default=None, alias="X-Admin-Key"),
    limit: int = 200,
):
    require_support_admin(x_admin_key)
    return {"events": await support_store.list_llm_usage_events(limit=limit)}


@router.get("/support/tickets")
async def admin_support_tickets(x_admin_key: str | None = Header(default=None, alias="X-Admin-Key")):
    require_support_admin(x_admin_key)
    return {"tickets": await support_store.list_all_tickets_admin()}


@router.patch("/support/tickets/{ticket_id}")
async def admin_support_ticket_patch(
    ticket_id: str,
    body: AdminTicketStatusIn,
    x_admin_key: str | None = Header(default=None, alias="X-Admin-Key"),
):
    require_support_admin(x_admin_key)
    updated = await support_store.update_ticket_status(ticket_id, body.status.strip())
    if not updated:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return {"ticket": updated}
