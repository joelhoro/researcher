from __future__ import annotations

from typing import Any

from .llm_request_context import LLMRequestContext
from . import support_store


def identity_system_prefix(ctx: LLMRequestContext) -> str:
    """Prepended to every system prompt so the model always knows the requester + agent surface."""
    return (
        "[LLM request identity — authoritative; do not invent a different requester]\n"
        f"- actor_type: {ctx.actor_type} (class of caller on the wire)\n"
        f"- principal_id: {ctx.principal_id} (opaque id for the human or operator this work is on behalf of)\n"
        f"- acting_agent_role: {ctx.acting_agent_role}\n"
        f"- task: {ctx.task}\n"
        f"- task_turn_index: {ctx.turn_index}\n"
    )


def _metadata_user_id(principal_id: str) -> str:
    """Anthropic metadata.user_id: opaque, no PII; cap length defensively."""
    pid = (principal_id or "anonymous").strip() or "anonymous"
    return pid[:128]


async def messages_create(
    client: Any,
    ctx: LLMRequestContext,
    *,
    model: str,
    max_tokens: int,
    system: str,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None,
) -> Any:
    combined_system = identity_system_prefix(ctx) + "\n" + system
    payload: dict[str, Any] = {
        "model": model,
        "max_tokens": max_tokens,
        "system": combined_system,
        "messages": messages,
        "metadata": {"user_id": _metadata_user_id(ctx.principal_id)},
    }
    if tools is not None:
        payload["tools"] = tools
    try:
        resp = await client.messages.create(**payload)
    except Exception as exc:
        await support_store.insert_llm_usage_event(
            actor_type=ctx.actor_type,
            principal_id=ctx.principal_id,
            acting_agent_role=ctx.acting_agent_role,
            task=ctx.task,
            turn_index=ctx.turn_index,
            model=model,
            input_tokens=None,
            output_tokens=None,
            stop_reason=None,
            api_message_id=None,
            error=str(exc)[:2000],
        )
        raise

    usage = getattr(resp, "usage", None)
    in_tok = getattr(usage, "input_tokens", None) if usage is not None else None
    out_tok = getattr(usage, "output_tokens", None) if usage is not None else None
    await support_store.insert_llm_usage_event(
        actor_type=ctx.actor_type,
        principal_id=ctx.principal_id,
        acting_agent_role=ctx.acting_agent_role,
        task=ctx.task,
        turn_index=ctx.turn_index,
        model=getattr(resp, "model", model),
        input_tokens=in_tok,
        output_tokens=out_tok,
        stop_reason=getattr(resp, "stop_reason", None),
        api_message_id=getattr(resp, "id", None),
        error=None,
    )
    return resp
