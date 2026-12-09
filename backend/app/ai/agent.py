from openai import AsyncOpenAI

from app.ai.config import (
    MAX_COMPLETION_TOKENS,
    MAX_HISTORY_MESSAGES,
    MAX_MESSAGE_CHARS,
    MAX_TOOL_ITERATIONS,
    MODEL,
)
from app.ai.context import ChatResult, ToolContext
from app.ai.prompts import system_prompt
from app.ai.tools.registry import TOOLS, handle_tool_calls

openai = AsyncOpenAI()


async def chat(message: str, history: list[dict], ctx: ToolContext) -> ChatResult:
    """history: prior {"role": "user"|"assistant", "content": str} messages."""
    message = message[:MAX_MESSAGE_CHARS]
    history = history[-MAX_HISTORY_MESSAGES:]
    messages = (
        [{"role": "system", "content": system_prompt}]
        + history
        + [{"role": "user", "content": message}]
    )

    prompt_tokens = 0
    completion_tokens = 0
    tools_called: list[str] = []

    for _ in range(MAX_TOOL_ITERATIONS + 1):
        response = await openai.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            max_completion_tokens=MAX_COMPLETION_TOKENS,
        )
        if response.usage:
            prompt_tokens += response.usage.prompt_tokens
            completion_tokens += response.usage.completion_tokens

        choice = response.choices[0]
        if choice.finish_reason != "tool_calls":
            return ChatResult(
                choice.message.content or "", prompt_tokens, completion_tokens, tools_called
            )

        messages.append(choice.message)
        tools_called.extend(call.function.name for call in choice.message.tool_calls)
        messages.extend(await handle_tool_calls(choice.message.tool_calls, ctx))

    return ChatResult(
        "Sorry, I couldn't finish that request. Please try again.",
        prompt_tokens,
        completion_tokens,
        tools_called,
    )
