from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import aiosqlite

_DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "support.sqlite3"
SUPPORT_DB_PATH = Path(os.getenv("SUPPORT_DB_PATH", str(_DEFAULT_DB)))
SESSION_CONTEXT_HOURS = int(os.getenv("SUPPORT_SESSION_CONTEXT_HOURS", "2"))


def _iso_now() -> str:
    return datetime.now(UTC).isoformat()


async def init_support_db() -> None:
    SUPPORT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(SUPPORT_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_messages (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        await db.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_chat_messages_user_time
            ON chat_messages (user_id, created_at)
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS feature_tickets (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                source TEXT NOT NULL DEFAULT 'chat',
                chat_message_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        await db.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_feature_tickets_status
            ON feature_tickets (status, created_at)
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS llm_usage_events (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                provider TEXT NOT NULL DEFAULT 'anthropic',
                actor_type TEXT NOT NULL,
                principal_id TEXT NOT NULL,
                acting_agent_role TEXT NOT NULL,
                task TEXT NOT NULL,
                turn_index INTEGER NOT NULL DEFAULT 0,
                model TEXT,
                input_tokens INTEGER,
                output_tokens INTEGER,
                stop_reason TEXT,
                api_message_id TEXT,
                error TEXT
            )
            """
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_llm_usage_created ON llm_usage_events (created_at)"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_llm_usage_agent ON llm_usage_events (acting_agent_role)"
        )
        await db.execute("CREATE INDEX IF NOT EXISTS idx_llm_usage_task ON llm_usage_events (task)")
        await db.commit()


async def insert_message(user_id: str, role: str, content: str) -> dict[str, Any]:
    mid = str(uuid4())
    created = _iso_now()
    async with aiosqlite.connect(SUPPORT_DB_PATH) as db:
        await db.execute(
            "INSERT INTO chat_messages (id, user_id, role, content, created_at) VALUES (?, ?, ?, ?, ?)",
            (mid, user_id, role, content, created),
        )
        await db.commit()
    return {"id": mid, "user_id": user_id, "role": role, "content": content, "created_at": created}


async def list_all_messages(user_id: str) -> list[dict[str, Any]]:
    async with aiosqlite.connect(SUPPORT_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT id, user_id, role, content, created_at FROM chat_messages WHERE user_id = ? ORDER BY created_at ASC",
            (user_id,),
        )
        rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def list_session_context_messages(user_id: str, *, hours: int = SESSION_CONTEXT_HOURS) -> list[dict[str, Any]]:
    cutoff = (datetime.now(UTC) - timedelta(hours=hours)).isoformat()
    async with aiosqlite.connect(SUPPORT_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            SELECT id, user_id, role, content, created_at FROM chat_messages
            WHERE user_id = ? AND created_at >= ?
            ORDER BY created_at ASC
            """,
            (user_id, cutoff),
        )
        rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def insert_ticket(
    user_id: str,
    title: str,
    description: str,
    *,
    source: str = "chat",
    chat_message_id: str | None = None,
    status: str = "open",
) -> dict[str, Any]:
    tid = str(uuid4())
    now = _iso_now()
    async with aiosqlite.connect(SUPPORT_DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO feature_tickets
            (id, user_id, title, description, status, source, chat_message_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (tid, user_id, title, description, status, source, chat_message_id, now, now),
        )
        await db.commit()
    return {
        "id": tid,
        "user_id": user_id,
        "title": title,
        "description": description,
        "status": status,
        "source": source,
        "chat_message_id": chat_message_id,
        "created_at": now,
        "updated_at": now,
    }


async def list_tickets_for_user(user_id: str) -> list[dict[str, Any]]:
    async with aiosqlite.connect(SUPPORT_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            SELECT id, user_id, title, description, status, source, chat_message_id, created_at, updated_at
            FROM feature_tickets WHERE user_id = ? ORDER BY created_at DESC
            """,
            (user_id,),
        )
        rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def list_all_tickets_admin() -> list[dict[str, Any]]:
    async with aiosqlite.connect(SUPPORT_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            SELECT id, user_id, title, description, status, source, chat_message_id, created_at, updated_at
            FROM feature_tickets ORDER BY created_at DESC
            """
        )
        rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def update_ticket_status(ticket_id: str, status: str) -> dict[str, Any] | None:
    now = _iso_now()
    async with aiosqlite.connect(SUPPORT_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT id FROM feature_tickets WHERE id = ?",
            (ticket_id,),
        )
        row = await cur.fetchone()
        if not row:
            return None
        await db.execute(
            "UPDATE feature_tickets SET status = ?, updated_at = ? WHERE id = ?",
            (status, now, ticket_id),
        )
        await db.commit()
        cur2 = await db.execute(
            """
            SELECT id, user_id, title, description, status, source, chat_message_id, created_at, updated_at
            FROM feature_tickets WHERE id = ?
            """,
            (ticket_id,),
        )
        updated = await cur2.fetchone()
    return dict(updated) if updated else None


async def insert_llm_usage_event(
    *,
    actor_type: str,
    principal_id: str,
    acting_agent_role: str,
    task: str,
    turn_index: int,
    model: str | None,
    input_tokens: int | None,
    output_tokens: int | None,
    stop_reason: str | None,
    api_message_id: str | None,
    error: str | None,
    provider: str = "anthropic",
) -> None:
    eid = str(uuid4())
    created = _iso_now()
    async with aiosqlite.connect(SUPPORT_DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO llm_usage_events (
                id, created_at, provider, actor_type, principal_id, acting_agent_role, task,
                turn_index, model, input_tokens, output_tokens, stop_reason, api_message_id, error
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                eid,
                created,
                provider,
                actor_type,
                principal_id,
                acting_agent_role,
                task,
                turn_index,
                model,
                input_tokens,
                output_tokens,
                stop_reason,
                api_message_id,
                error,
            ),
        )
        await db.commit()


async def list_llm_usage_events(*, limit: int = 200) -> list[dict[str, Any]]:
    lim = max(1, min(limit, 2000))
    async with aiosqlite.connect(SUPPORT_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            SELECT id, created_at, provider, actor_type, principal_id, acting_agent_role, task,
                   turn_index, model, input_tokens, output_tokens, stop_reason, api_message_id, error
            FROM llm_usage_events
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (lim,),
        )
        rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def llm_usage_summary() -> dict[str, Any]:
    """Aggregates for admin dashboard."""
    async with aiosqlite.connect(SUPPORT_DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        cur = await db.execute(
            """
            SELECT
              COUNT(*) AS calls,
              COALESCE(SUM(COALESCE(input_tokens, 0)), 0) AS input_tokens,
              COALESCE(SUM(COALESCE(output_tokens, 0)), 0) AS output_tokens,
              COALESCE(SUM(CASE WHEN error IS NOT NULL THEN 1 ELSE 0 END), 0) AS errors
            FROM llm_usage_events
            """
        )
        trow = await cur.fetchone()
        totals = dict(trow) if trow else {"calls": 0, "input_tokens": 0, "output_tokens": 0, "errors": 0}

        cur = await db.execute(
            """
            SELECT acting_agent_role AS key,
                   COUNT(*) AS calls,
                   SUM(COALESCE(input_tokens, 0)) AS input_tokens,
                   SUM(COALESCE(output_tokens, 0)) AS output_tokens,
                   SUM(CASE WHEN error IS NOT NULL THEN 1 ELSE 0 END) AS errors
            FROM llm_usage_events
            GROUP BY acting_agent_role
            ORDER BY calls DESC
            """
        )
        by_agent = [dict(r) for r in await cur.fetchall()]

        cur = await db.execute(
            """
            SELECT task AS key,
                   COUNT(*) AS calls,
                   SUM(COALESCE(input_tokens, 0)) AS input_tokens,
                   SUM(COALESCE(output_tokens, 0)) AS output_tokens,
                   SUM(CASE WHEN error IS NOT NULL THEN 1 ELSE 0 END) AS errors
            FROM llm_usage_events
            GROUP BY task
            ORDER BY calls DESC
            """
        )
        by_task = [dict(r) for r in await cur.fetchall()]

        cur = await db.execute(
            """
            SELECT actor_type AS key,
                   COUNT(*) AS calls,
                   SUM(COALESCE(input_tokens, 0)) AS input_tokens,
                   SUM(COALESCE(output_tokens, 0)) AS output_tokens
            FROM llm_usage_events
            GROUP BY actor_type
            ORDER BY calls DESC
            """
        )
        by_actor_type = [dict(r) for r in await cur.fetchall()]

        cur = await db.execute(
            """
            SELECT principal_id AS key,
                   COUNT(*) AS calls,
                   SUM(COALESCE(input_tokens, 0)) AS input_tokens,
                   SUM(COALESCE(output_tokens, 0)) AS output_tokens
            FROM llm_usage_events
            WHERE error IS NULL
            GROUP BY principal_id
            ORDER BY calls DESC
            LIMIT 40
            """
        )
        by_principal = [dict(r) for r in await cur.fetchall()]

        cur = await db.execute(
            """
            SELECT substr(created_at, 1, 10) AS key,
                   COUNT(*) AS calls,
                   SUM(COALESCE(input_tokens, 0)) AS input_tokens,
                   SUM(COALESCE(output_tokens, 0)) AS output_tokens
            FROM llm_usage_events
            GROUP BY substr(created_at, 1, 10)
            ORDER BY key DESC
            LIMIT 30
            """
        )
        by_day = [dict(r) for r in await cur.fetchall()]

        cur = await db.execute(
            """
            SELECT acting_agent_role AS agent_role, task,
                   COUNT(*) AS calls,
                   SUM(COALESCE(input_tokens, 0)) AS input_tokens,
                   SUM(COALESCE(output_tokens, 0)) AS output_tokens
            FROM llm_usage_events
            GROUP BY acting_agent_role, task
            ORDER BY calls DESC
            LIMIT 80
            """
        )
        by_agent_and_task = [dict(r) for r in await cur.fetchall()]

    return {
        "totals": totals,
        "by_agent_role": by_agent,
        "by_task": by_task,
        "by_actor_type": by_actor_type,
        "by_principal": by_principal,
        "by_day": by_day,
        "by_agent_role_and_task": by_agent_and_task,
    }
