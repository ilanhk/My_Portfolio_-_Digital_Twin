import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from app.ai import agent
from app.ai.config import MAX_TOOL_ITERATIONS
from app.ai.context import ToolContext


def completion(content=None, tool_names=(), prompt_tokens=10, completion_tokens=2):
    tool_calls = [
        SimpleNamespace(
            id=f"call-{index}",
            function=SimpleNamespace(name=name, arguments="{}"),
        )
        for index, name in enumerate(tool_names)
    ]
    message = SimpleNamespace(content=content, tool_calls=tool_calls or None)
    choice = SimpleNamespace(
        finish_reason="tool_calls" if tool_calls else "stop", message=message
    )
    usage = SimpleNamespace(prompt_tokens=prompt_tokens, completion_tokens=completion_tokens)
    return SimpleNamespace(choices=[choice], usage=usage)


def fake_openai(responses):
    client = Mock()
    client.chat.completions.create = AsyncMock(side_effect=responses)
    return client


class AgentToolLoopTests(unittest.IsolatedAsyncioTestCase):
    def context(self):
        return ToolContext(db=Mock(), conversation_id=1)

    async def test_tool_results_are_fed_back_and_usage_is_summed(self):
        client = fake_openai([
            completion(tool_names=["search_portfolio"]),
            completion(content="Final answer", prompt_tokens=30, completion_tokens=8),
        ])
        tool_result = [{"role": "tool", "tool_call_id": "call-0", "content": "{}"}]
        handler = AsyncMock(return_value=tool_result)

        with patch.object(agent, "openai", client), patch.object(
            agent, "handle_tool_calls", handler
        ):
            result = await agent.chat("Question", [], self.context())

        self.assertEqual(result.reply, "Final answer")
        self.assertEqual(result.tools_called, ["search_portfolio"])
        self.assertEqual((result.prompt_tokens, result.completion_tokens), (40, 10))
        handler.assert_awaited_once()
        second_messages = client.chat.completions.create.await_args_list[1].kwargs["messages"]
        self.assertEqual(second_messages[-1], tool_result[0])

    async def test_iteration_cap_stops_a_runaway_tool_loop(self):
        client = fake_openai(
            [completion(tool_names=["search_portfolio"]) for _ in range(MAX_TOOL_ITERATIONS + 5)]
        )
        handler = AsyncMock(return_value=[])

        with patch.object(agent, "openai", client), patch.object(
            agent, "handle_tool_calls", handler
        ):
            result = await agent.chat("Question", [], self.context())

        self.assertEqual(client.chat.completions.create.await_count, MAX_TOOL_ITERATIONS + 1)
        self.assertIn("couldn't finish", result.reply)
        self.assertEqual(len(result.tools_called), MAX_TOOL_ITERATIONS + 1)

    async def test_truncated_response_is_not_returned_as_complete(self):
        response = completion(content="An incomplete answer")
        response.choices[0].finish_reason = "length"
        with patch.object(agent, "openai", fake_openai([response])):
            with self.assertRaisesRegex(ValueError, "completion token limit"):
                await agent.chat("Question", [], self.context())

    async def test_title_generation_normalizes_output_and_reports_usage(self):
        client = fake_openai([completion(content='  "A short\n title" ', prompt_tokens=7, completion_tokens=3)])
        with patch.object(agent, "openai", client):
            title, prompt, output = await agent.generate_conversation_title("First message")
        self.assertEqual((title, prompt, output), ("A short title", 7, 3))
        self.assertEqual(client.chat.completions.create.await_args.kwargs["messages"][-1]["content"], "First message")

    async def test_title_generation_rejects_empty_response(self):
        client = fake_openai([completion(content=" ")])
        with patch.object(agent, "openai", client), self.assertRaises(ValueError):
            await agent.generate_conversation_title("First message")


if __name__ == "__main__":
    unittest.main()
