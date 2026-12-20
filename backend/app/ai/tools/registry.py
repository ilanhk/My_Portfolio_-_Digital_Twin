import json
import logging
from typing import Any, Awaitable, Callable

from pydantic import BaseModel, ValidationError

from app.ai.context import ToolContext
from app.ai.tools.get_availability_or_contact import (
    GET_AVAILABILITY_OR_CONTACT_TOOL,
    AvailabilityOrContactInput,
    get_availability_or_contact,
)
from app.ai.tools.get_github_repo import (
    GET_GITHUB_REPO_TOOL,
    GitHubRepoInput,
    get_github_repo,
)
from app.ai.tools.notify_owner import (
    NOTIFY_OWNER_TOOL,
    NotifyOwnerInput,
    notify_owner,
)
from app.ai.tools.record_unknown_question import (
    RECORD_UNKNOWN_QUESTION_TOOL,
    UnknownQuestionInput,
    record_unknown_question,
)
from app.ai.tools.search_portfolio import (
    SEARCH_PORTFOLIO_TOOL,
    SearchPortfolioInput,
    search_portfolio,
)
from app.ai.tools.update_recruiter_profile import (
    UPDATE_RECRUITER_PROFILE_TOOL,
    RecruiterProfileInput,
    update_recruiter_profile,
)

logger = logging.getLogger(__name__)

TOOLS = [
    GET_AVAILABILITY_OR_CONTACT_TOOL,
    NOTIFY_OWNER_TOOL,
    RECORD_UNKNOWN_QUESTION_TOOL,
    GET_GITHUB_REPO_TOOL,
    UPDATE_RECRUITER_PROFILE_TOOL,
    SEARCH_PORTFOLIO_TOOL,
]


async def _get_availability_or_contact(ctx: ToolContext, args: AvailabilityOrContactInput) -> dict:
    return await get_availability_or_contact(args)


async def _notify_owner(ctx: ToolContext, args: NotifyOwnerInput) -> dict:
    if not ctx.consent_to_save:
        return {
            "sent": False,
            "error": "Consent to save and share recruiter details is required",
        }
    return await notify_owner(ctx.db, ctx.conversation_id, args)


async def _record_unknown_question(ctx: ToolContext, args: UnknownQuestionInput) -> dict:
    return await record_unknown_question(ctx.db, ctx.conversation_id, args)


async def _get_github_repo(ctx: ToolContext, args: GitHubRepoInput) -> dict:
    return await get_github_repo(args)


async def _search_portfolio(ctx: ToolContext, args: SearchPortfolioInput) -> dict:
    return await search_portfolio(args)


async def _update_recruiter_profile(ctx: ToolContext, args: RecruiterProfileInput) -> dict:
    return await update_recruiter_profile(
        ctx.db,
        args,
        authenticated_user_id=ctx.user_id,
        consent_to_save=ctx.consent_to_save,
        conversation_id=ctx.conversation_id,
    )


# tool name -> (input model, handler)
HANDLERS: dict[str, tuple[type[BaseModel], Callable[[ToolContext, Any], Awaitable[dict]]]] = {
    "get_availability_or_contact": (AvailabilityOrContactInput, _get_availability_or_contact),
    "notify_owner": (NotifyOwnerInput, _notify_owner),
    "record_unknown_question": (UnknownQuestionInput, _record_unknown_question),
    "get_github_repo": (GitHubRepoInput, _get_github_repo),
    "update_recruiter_profile": (RecruiterProfileInput, _update_recruiter_profile),
    "search_portfolio": (SearchPortfolioInput, _search_portfolio),
}


async def _run_tool(tool_call, ctx: ToolContext) -> dict:
    name = tool_call.function.name
    entry = HANDLERS.get(name)
    if entry is None:
        return {"error": f"Unknown tool: {name}"}

    model, handler = entry
    try:
        raw = json.loads(tool_call.function.arguments)
        if not isinstance(raw, dict):
            return {"error": "Invalid arguments"}
        if name == "notify_owner":
            # Required by the input model, so always set by the server
            raw["conversation_id"] = ctx.conversation_id
        args = model.model_validate(raw)
        return await handler(ctx, args)
    except (json.JSONDecodeError, ValidationError):
        return {"error": "Invalid arguments"}
    except Exception:
        logger.exception("Tool %s failed", name)
        return {"error": "Tool failed"}


async def handle_tool_calls(tool_calls, ctx: ToolContext) -> list[dict]:
    """Run tool calls one after another, since they share one DB session."""
    results = []
    for tool_call in tool_calls:
        logger.info("Tool called: %s", tool_call.function.name)
        output = await _run_tool(tool_call, ctx)
        results.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(output, default=str),
            }
        )
    return results
