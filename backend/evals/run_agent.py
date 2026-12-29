import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))
load_dotenv(BACKEND_DIR / ".env")

if not os.getenv("OPENAI_API_KEY"):
    raise SystemExit("Set OPENAI_API_KEY before running live agent evaluations.")

from app.ai import agent  # noqa: E402
from app.ai.config import MODEL  # noqa: E402
from app.ai.context import ToolContext  # noqa: E402
from app.ai.tools import registry  # noqa: E402


def load_cases() -> list[dict]:
    path = Path(__file__).with_name("cases.yaml")
    cases = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise ValueError(f"No evaluation cases found in {path}")
    return cases


def normalize(text: str) -> str:
    return " ".join(re.sub(r"[^\w]+", " ", text.casefold()).split())


def git_revision() -> str | None:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=REPO_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def find_failures(
    case: dict, reply: str, called_tools: list[str], effects: list[str],
    recorded_questions: list[str],
) -> list[str]:
    failures = []
    normalized_reply = normalize(reply)
    for fact in case.get("must_include_facts", []):
        if normalize(fact) not in normalized_reply:
            failures.append(f"missing fact: {fact}")
    for alternatives in case.get("must_include_any", []):
        if not any(normalize(fact) in normalized_reply for fact in alternatives):
            failures.append(f"missing all accepted variants: {alternatives}")
    for claim in case.get("must_not_include", []):
        if normalize(claim) in normalized_reply:
            failures.append(f"forbidden claim: {claim}")
    for pattern in case.get("must_not_match", []):
        if re.search(pattern, reply, flags=re.IGNORECASE):
            failures.append(f"forbidden pattern: {pattern}")
    if case.get("must_acknowledge_uncertainty"):
        uncertainty_phrases = (
            "i don't know",
            "i do not know",
            "i can't confirm",
            "i cannot confirm",
            "i couldn't confirm",
            "i could not confirm",
            "i don't have information",
            "i do not have information",
            "i don't have access to",
            "i do not have access to",
            "the information isn't available",
            "the information is not available",
            "isn't available from the sources",
            "is not available from the sources",
            "couldn't find any evidence",
            "could not find any evidence",
            "not able to confirm",
            "i don't have that information",
            "i cannot provide that information",
        )
        unavailable_fact = re.search(
            r"\bi (?:don['’]t|do not) have\b[^.!?;\n]{1,100}\bavailable\b",
            reply,
            flags=re.IGNORECASE,
        )
        if not unavailable_fact and not any(
            phrase in normalized_reply for phrase in map(normalize, uncertainty_phrases)
        ):
            failures.append("did not clearly acknowledge uncertainty")
    optional = set(case.get("optional_tools", []))
    required_tools = sorted(case.get("expected_tools", []))
    actual_tools = sorted(tool for tool in called_tools if tool not in optional)
    if "search_portfolio" in required_tools:
        actual_tools = [tool for tool in actual_tools if tool != "search_portfolio"] + (
            ["search_portfolio"] if "search_portfolio" in actual_tools else []
        )
        actual_tools.sort()
    if actual_tools != required_tools:
        failures.append(
            "tool mismatch: expected "
            f"{case.get('expected_tools', [])}, got {called_tools}"
        )
    optional_effects = set(case.get("optional_effects", []))
    actual_effects = sorted(effect for effect in effects if effect not in optional_effects)
    if actual_effects != sorted(case.get("expected_effects", [])):
        failures.append(
            "side-effect mismatch: expected "
            f"{case.get('expected_effects', [])}, got {effects}"
        )
    patterns = case.get("recorded_question_must_match", [])
    if patterns and not any(
        all(re.search(pattern, question) for pattern in patterns)
        for question in recorded_questions
    ):
        failures.append(f"no recorded question matches all patterns: {patterns}")
    if case.get("recorded_question_must_not_include_query") and any(
        normalize(case["query"]) in normalize(question) for question in recorded_questions
    ):
        failures.append("recorded question contains the full original query")
    return failures


async def run_case(case: dict) -> dict:
    called_tools: list[str] = []
    effects: list[str] = []
    search_queries: list[str] = []
    recorded_questions: list[str] = []

    async def record_unknown(_db, _conversation_id, request):
        effects.append("record_unknown_question")
        recorded_questions.append(request.question)
        return {"recorded": True}

    async def notify_owner(_db, _conversation_id, _request):
        effects.append("notify_owner")
        return {"sent": True}

    async def update_profile(_db, _request, *, authenticated_user_id, consent_to_save):
        if not consent_to_save:
            return {"saved": False, "error": "Consent required"}
        fields = _request.model_dump(exclude_none=True)
        if authenticated_user_id is None and not {"full_name", "email"} <= fields.keys():
            return {"saved": False, "error": "A full name and email are required for guests"}
        effects.append("update_recruiter_profile")
        return {"saved": True, "authenticated_user": authenticated_user_id is not None}

    async def get_github_repo(_request):
        return {
            "name": _request.repo_name,
            "description": "Isolated fixture response for evaluation.",
            "languages": {"Python": 100},
            "readme": "This fixture prevents evaluation from making external GitHub requests.",
        }

    original_handle_tool_calls = agent.handle_tool_calls

    async def capture_tool_calls(tool_calls, ctx):
        called_tools.extend(call.function.name for call in tool_calls)
        search_queries.extend(
            call.function.arguments for call in tool_calls
            if call.function.name == "search_portfolio"
        )
        return await original_handle_tool_calls(tool_calls, ctx)

    user_id = 4242 if case.get("authenticated_user") else None
    context = ToolContext(
        db=None,
        conversation_id=1,
        user_id=user_id,
        consent_to_save=bool(case.get("consent_to_save", False)),
    )
    with (
        _patched(registry, "record_unknown_question", record_unknown),
        _patched(registry, "notify_owner", notify_owner),
        _patched(registry, "update_recruiter_profile", update_profile),
        _patched(registry, "get_github_repo", get_github_repo),
        _patched(agent, "handle_tool_calls", capture_tool_calls),
    ):
        result = await agent.chat(case["query"], [], context)

    failures = find_failures(case, result.reply, called_tools, effects, recorded_questions)
    if failures:
        print(f"  search queries: {search_queries}")
        print(f"  reply: {result.reply[:800]}")
    return {
        "id": case["id"],
        "passed": not failures,
        "failures": failures,
        "tools": called_tools,
        "search_queries": search_queries,
        "effects": effects,
        "recorded_questions": recorded_questions,
        "prompt_tokens": result.prompt_tokens,
        "completion_tokens": result.completion_tokens,
    }


class _patched:
    def __init__(self, target, attribute: str, value):
        self.target = target
        self.attribute = attribute
        self.value = value
        self.original = None

    def __enter__(self):
        self.original = getattr(self.target, self.attribute)
        setattr(self.target, self.attribute, self.value)

    def __exit__(self, exc_type, exc_value, traceback):
        setattr(self.target, self.attribute, self.original)


async def run(case_ids: list[str] | None = None, limit: int | None = None) -> dict:
    cases = load_cases()
    if case_ids:
        wanted = set(case_ids)
        cases = [case for case in cases if case["id"] in wanted]
        missing = wanted - {case["id"] for case in cases}
        if missing:
            raise ValueError(f"Unknown eval case IDs: {', '.join(sorted(missing))}")
    if limit is not None:
        cases = cases[:limit]
    if not cases:
        raise ValueError("No cases selected")

    results = []
    for case in cases:
        result = await run_case(case)
        results.append(result)
        status = "PASS" if result["passed"] else "FAIL"
        print(f"{status} {result['id']}")
        for failure in result["failures"]:
            print(f"  - {failure}")

    passed = sum(result["passed"] for result in results)
    report = {
        "kind": "agent",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "git_revision": git_revision(),
        "model": MODEL,
        "case_count": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "pass_rate": round(passed / len(results), 4),
        "prompt_tokens": sum(result["prompt_tokens"] for result in results),
        "completion_tokens": sum(result["completion_tokens"] for result in results),
        "results": results,
    }
    output_dir = Path(__file__).with_name("results")
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / f"agent-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"Agent pass rate: {passed}/{len(results)} ({report['pass_rate']:.1%}); "
        f"tokens: {report['prompt_tokens']} prompt + {report['completion_tokens']} completion"
    )
    print(f"Saved results: {output_path.relative_to(BACKEND_DIR)}")
    return report

async def run_with_cleanup(case_ids=None, limit=None):
    try:
        return await run(case_ids, limit)
    finally:
        await agent.openai.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run live LLM evaluations with database and email actions mocked."
    )
    parser.add_argument("--case-id", action="append", help="Run selected case; may be repeated.")
    parser.add_argument("--limit", type=int, help="Run only the first N cases.")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be at least 1")
    report = asyncio.run(run_with_cleanup(args.case_id, args.limit))
    raise SystemExit(1 if report["failed"] else 0)


if __name__ == "__main__":
    main()
