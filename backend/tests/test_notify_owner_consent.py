import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from app.ai.context import ToolContext
from app.ai.tools.registry import handle_tool_calls


def notify_call(arguments):
    return SimpleNamespace(
        id="notify-1",
        function=SimpleNamespace(name="notify_owner", arguments=json.dumps(arguments)),
    )


class NotifyOwnerConsentTests(unittest.IsolatedAsyncioTestCase):
    async def test_visitor_profile_uses_server_conversation_id(self):
        context = ToolContext(db=Mock(), conversation_id=52, consent_to_save=True)
        call = SimpleNamespace(
            id="profile-1",
            function=SimpleNamespace(
                name="update_recruiter_profile",
                arguments=json.dumps({"full_name": "Guest", "email": "guest@example.com"}),
            ),
        )
        save = AsyncMock(return_value={"saved": True})
        with patch("app.ai.tools.registry.update_recruiter_profile", save):
            await handle_tool_calls([call], context)
        self.assertEqual(save.await_args.kwargs["conversation_id"], 52)
        self.assertTrue(save.await_args.kwargs["consent_to_save"])

    async def test_no_consent_blocks_notification(self):
        db = Mock()
        notify = AsyncMock(return_value={"sent": True})
        context = ToolContext(db=db, conversation_id=52, consent_to_save=False)
        args = {
            "recruiter_name": "Alex Recruiter",
            "job_title": "Backend Engineer",
            "job_description": "Build APIs",
            "recruiter_email": "alex@example.com",
        }

        with patch("app.ai.tools.registry.notify_owner", notify):
            result = await handle_tool_calls([notify_call(args)], context)

        self.assertEqual(
            json.loads(result[0]["content"]),
            {
                "sent": False,
                "error": "Consent to save and share recruiter details is required",
            },
        )
        notify.assert_not_awaited()

    async def test_single_consent_allows_notify_with_server_conversation_id(self):
        db = Mock()
        notify = AsyncMock(return_value={"sent": True})
        context = ToolContext(db=db, conversation_id=52, consent_to_save=True)
        args = {
            "recruiter_name": "Alex Recruiter",
            "job_title": "Backend Engineer",
            "job_description": "Build APIs",
            "recruiter_email": "alex@example.com",
            "conversation_id": 999,
        }

        with patch("app.ai.tools.registry.notify_owner", notify):
            result = await handle_tool_calls([notify_call(args)], context)

        self.assertEqual(json.loads(result[0]["content"]), {"sent": True})
        notify.assert_awaited_once()
        self.assertEqual(notify.await_args.args[1], 52)
        self.assertEqual(notify.await_args.args[2].conversation_id, 52)


if __name__ == "__main__":
    unittest.main()
