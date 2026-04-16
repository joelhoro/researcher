from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

from ..admin_auth import require_support_admin
from ..support_specialist import generate_support_reply
from .. import support_store

router = APIRouter(prefix="/api/support", tags=["support"])


def _user_id(request: Request) -> str:
    uid = getattr(request.state, "support_user_id", None)
    if not uid:
        raise HTTPException(status_code=500, detail="Support session middleware not configured")
    return str(uid)


class ChatMessageIn(BaseModel):
    content: str = Field(..., min_length=1, max_length=8000)


class TicketCreateIn(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=8000)


class TicketStatusIn(BaseModel):
    status: str = Field(..., min_length=2, max_length=64)


@router.get("/chat/history")
async def chat_history(request: Request):
    uid = _user_id(request)
    messages = await support_store.list_all_messages(uid)
    return {
        "messages": messages,
        "session_context_hours": support_store.SESSION_CONTEXT_HOURS,
    }


@router.post("/chat/message")
async def chat_message(body: ChatMessageIn, request: Request):
    uid = _user_id(request)
    content = body.content.strip()
    await support_store.insert_message(uid, "user", content)
    try:
        ctx = await support_store.list_session_context_messages(uid)
        reply_text, tickets = await generate_support_reply(user_id=uid, context_messages=ctx)
    except Exception:
        reply_text = (
            "Sorry — something went wrong while reaching the assistant. "
            "Please try again in a moment, or use the Documentation page for product help."
        )
        tickets = []
    assistant_row = await support_store.insert_message(uid, "assistant", reply_text)
    return {
        "assistant_message": assistant_row,
        "tickets_created": tickets,
    }


@router.post("/tickets")
async def create_ticket(body: TicketCreateIn, request: Request):
    uid = _user_id(request)
    ticket = await support_store.insert_ticket(
        uid,
        body.title.strip(),
        body.description.strip(),
        source="user_form",
    )
    return {"ticket": ticket}


@router.get("/my-tickets")
async def my_tickets(request: Request):
    uid = _user_id(request)
    return {"tickets": await support_store.list_tickets_for_user(uid)}


@router.get("/admin/tickets")
async def admin_list_tickets(request: Request, x_admin_key: str | None = Header(default=None, alias="X-Admin-Key")):
    require_support_admin(x_admin_key)
    return {"tickets": await support_store.list_all_tickets_admin()}


@router.patch("/admin/tickets/{ticket_id}")
async def admin_update_ticket(
    ticket_id: str,
    body: TicketStatusIn,
    request: Request,
    x_admin_key: str | None = Header(default=None, alias="X-Admin-Key"),
):
    require_support_admin(x_admin_key)
    updated = await support_store.update_ticket_status(ticket_id, body.status.strip())
    if not updated:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return {"ticket": updated}
