from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from . import support_store
from .llm_anthropic import messages_create as anthropic_messages_create
from .llm_request_context import LLMRequestContext

PRODUCT_DOCS_MAX_CHARS = 14_000

TICKET_TOOL = {
    "name": "create_feature_ticket",
    "description": (
        "Create a feature or improvement ticket when the user clearly asks for a new capability, "
        "reports a gap, or gives actionable product feedback. Use a short title and a fuller description."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "title": {"type": "string", "description": "Short ticket title"},
            "description": {"type": "string", "description": "Details for admins and downstream agents"},
        },
        "required": ["title", "description"],
    },
}


def _load_product_context() -> str:
    specs = Path(__file__).resolve().parents[1] / "docs" / "specs.md"
    if not specs.exists():
        return "Product documentation path missing."
    text = specs.read_text(encoding="utf-8")
    if len(text) > PRODUCT_DOCS_MAX_CHARS:
        return text[:PRODUCT_DOCS_MAX_CHARS] + "\n\n[... truncated for context window ...]"
    return text


def _system_prompt() -> str:
    return f"""You are the Customer Service Specialist for the Market Anomaly Detection web application.

You help users understand the product, navigate the UI, and interpret findings. Be concise, friendly, and accurate.
If you are unsure, say so and point users to the Documentation page in the app.

When a user describes a feature they want, an improvement, or clear product feedback that should be tracked,
call the tool `create_feature_ticket` with a helpful title and description. After the tool succeeds, briefly
confirm to the user that you logged their feedback for the platform admin team (and that downstream agents may pick it up).

You only receive conversation context from the current session (messages from roughly the last {support_store.SESSION_CONTEXT_HOURS} hours).
Older messages exist for the user's full history but are not shown to you—do not claim you remember details outside this window.

Product specification excerpt:
---
{_load_product_context()}
---
"""


def _anthropic_messages_from_context(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in rows:
        role = row["role"]
        if role not in ("user", "assistant"):
            continue
        out.append({"role": role, "content": row["content"]})
    return out


async def generate_support_reply(
    *,
    user_id: str,
    context_messages: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]]]:
    """
    context_messages: rows including the latest user message, last N hours only.
    Returns (assistant_plain_text, tickets_created_summary).
    """
    api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    msgs = _anthropic_messages_from_context(context_messages)
    if not msgs or msgs[-1]["role"] != "user":
        return "No user message to respond to.", []

    if not api_key:
        return _fallback_reply(str(msgs[-1]["content"])), []

    try:
        from anthropic import AsyncAnthropic
    except ImportError:
        return _fallback_reply(str(msgs[-1]["content"])), []

    try:
        client = AsyncAnthropic(api_key=api_key)
        model = os.getenv("SUPPORT_ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
        tools = [
            {
                "name": TICKET_TOOL["name"],
                "description": TICKET_TOOL["description"],
                "input_schema": TICKET_TOOL["input_schema"],
            }
        ]

        api_messages: list[dict[str, Any]] = list(msgs)
        created: list[dict[str, Any]] = []

        for turn in range(3):
            ctx = LLMRequestContext(
                actor_type="end_user",
                principal_id=user_id,
                acting_agent_role="customer_service_specialist",
                task="support_chat",
                turn_index=turn,
            )
            resp = await anthropic_messages_create(
                client,
                ctx,
                model=model,
                max_tokens=1024,
                system=_system_prompt(),
                messages=api_messages,
                tools=tools,
            )

            text_parts: list[str] = []
            tool_uses: list[Any] = []
            for block in resp.content:
                btype = getattr(block, "type", None)
                if btype == "text":
                    text_parts.append(getattr(block, "text", "") or "")
                elif btype == "tool_use":
                    tool_uses.append(block)

            if not tool_uses:
                return (
                    "\n".join(text_parts).strip() or "Thanks for your message. How else can I help?",
                    created,
                )

            tool_result_payloads: list[dict[str, Any]] = []
            for block in tool_uses:
                bid = getattr(block, "id", "")
                name = getattr(block, "name", "")
                raw_input = getattr(block, "input", {})
                if name != "create_feature_ticket":
                    tool_result_payloads.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": bid,
                            "content": json.dumps({"error": "unknown tool"}),
                        }
                    )
                    continue
                inp = raw_input if isinstance(raw_input, dict) else {}
                title = str(inp.get("title", "Feature request")).strip() or "Feature request"
                description = str(inp.get("description", "")).strip() or "(no description)"
                ticket = await support_store.insert_ticket(
                    user_id,
                    title,
                    description,
                    source="chat",
                    chat_message_id=None,
                )
                created.append({"id": ticket["id"], "title": ticket["title"]})
                tool_result_payloads.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": bid,
                        "content": json.dumps({"ok": True, "ticket_id": ticket["id"]}),
                    }
                )

            assistant_blocks: list[dict[str, Any]] = []
            for block in resp.content:
                btype = getattr(block, "type", None)
                if btype == "text":
                    assistant_blocks.append({"type": "text", "text": getattr(block, "text", "")})
                elif btype == "tool_use":
                    assistant_blocks.append(
                        {
                            "type": "tool_use",
                            "id": getattr(block, "id", ""),
                            "name": getattr(block, "name", ""),
                            "input": getattr(block, "input", {}),
                        }
                    )
            api_messages.append({"role": "assistant", "content": assistant_blocks})
            api_messages.append({"role": "user", "content": tool_result_payloads})

        return "Thanks — I've logged your feedback for the team.", created
    except Exception:
        return (
            "The assistant is temporarily unavailable. "
            "You can still browse the Documentation page, or try again shortly.",
            [],
        )


def _fallback_reply(last_user: str) -> str:
    return (
        "I'm the Customer Service Specialist for Market Anomaly Detection. "
        "I can explain findings panels, running the agent, and the Documentation page. "
        "For AI-powered answers, set ANTHROPIC_API_KEY on the server.\n\n"
        f"You said: {last_user[:500]}{'…' if len(last_user) > 500 else ''}"
    )
