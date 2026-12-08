import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai import config
from app.ai.context import ToolContext
from app.ai.tools.registry import TOOLS, handle_tool_calls


def tool_call(arguments):
    return SimpleNamespace(
        id="call-1",
        function=SimpleNamespace(name="get_availability_or_contact", arguments=arguments),
    )


class AvailabilityOrContactTests(unittest.IsolatedAsyncioTestCase):
    async def test_dispatch_returns_only_configured_public_values(self):
        context = ToolContext(db=Mock(spec=AsyncSession), conversation_id=1)
        with patch.multiple(
            config,
            PUBLIC_EMAIL="public@example.invalid",
            PUBLIC_LINKEDIN_URL=None,
            PUBLIC_CV_URL="https://example.invalid/cv",
            PUBLIC_LOCATION=None,
            OPEN_TO_WORK=False,
        ):
            result = await handle_tool_calls([tool_call("{}")], context)

        self.assertIn("get_availability_or_contact", [tool["function"]["name"] for tool in TOOLS])
        self.assertEqual(
            json.loads(result[0]["content"]),
            {
                "email": "public@example.invalid",
                "linkedin_url": None,
                "cv_url": "https://example.invalid/cv",
                "location": None,
                "open_to_work": False,
            },
        )
        self.assertEqual(result[0]["tool_call_id"], "call-1")

    async def test_dispatch_rejects_unexpected_arguments(self):
        context = ToolContext(db=Mock(spec=AsyncSession), conversation_id=1)
        result = await handle_tool_calls([tool_call('{"email": "wrong"}')], context)
        self.assertEqual(json.loads(result[0]["content"]), {"error": "Invalid arguments"})

    async def test_cv_matches_role_with_seniority_and_punctuation(self):
        context = ToolContext(db=Mock(spec=AsyncSession), conversation_id=1)
        with patch.object(config, "CV_URLS", {"full stack": "https://example.invalid/full"}):
            result = await handle_tool_calls([
                tool_call('{"job_title": "Senior Full-Stack Developer/Engineer"}')
            ], context)
        data = json.loads(result[0]["content"])
        self.assertEqual(data["cv_url"], "https://example.invalid/full")
        self.assertIsNone(data["cv_message"])

    async def test_missing_and_ambiguous_roles_do_not_return_a_cv(self):
        context = ToolContext(db=Mock(spec=AsyncSession), conversation_id=1)
        urls = {"backend": "https://example.invalid/backend", "frontend": None}
        with patch.object(config, "CV_URLS", urls), patch.object(
            config, "PUBLIC_CV_URL", "https://example.invalid/general"
        ):
            for title, expected in (
                ("Backend and frontend engineer", "clarify"),
                ("Frontend developer", "No matching CV"),
                ("Embedded engineer", "No matching CV"),
                ("Backendless engineer", "No matching CV"),
            ):
                with self.subTest(title=title):
                    result = await handle_tool_calls(
                        [tool_call(json.dumps({"job_title": title}))], context
                    )
                    data = json.loads(result[0]["content"])
                    self.assertIsNone(data["cv_url"])
                    self.assertIn(expected, data["cv_message"])

    async def test_rejects_invalid_job_titles(self):
        context = ToolContext(db=Mock(spec=AsyncSession), conversation_id=1)
        for title in ("   ", "a" * 256):
            with self.subTest(title=title):
                result = await handle_tool_calls(
                    [tool_call(json.dumps({"job_title": title}))], context
                )
                self.assertEqual(json.loads(result[0]["content"]), {"error": "Invalid arguments"})

    async def test_availability_distinguishes_yes_no_and_unknown(self):
        context = ToolContext(db=Mock(spec=AsyncSession), conversation_id=1)
        for value in (True, False, None):
            with self.subTest(value=value), patch.object(config, "OPEN_TO_WORK", value):
                result = await handle_tool_calls([tool_call("{}")], context)
                self.assertIs(json.loads(result[0]["content"])["open_to_work"], value)


if __name__ == "__main__":
    unittest.main()
