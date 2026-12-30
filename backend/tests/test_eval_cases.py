import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import yaml
from pypdf import PdfReader

from app.ai.context import ChatResult
from app.ai.tools.registry import HANDLERS

with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
    from evals import run_agent

from evals import run_retrieval


BACKEND_DIR = Path(__file__).resolve().parents[1]


class EvaluationCaseTests(unittest.TestCase):
    def test_cases_have_unique_ids_valid_tools_and_real_sources(self):
        cases = yaml.safe_load((BACKEND_DIR / "evals" / "cases.yaml").read_text(encoding="utf-8"))
        ids = [case["id"] for case in cases]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(cases), 20)
        self.assertTrue(all(not case["id"].startswith("<") for case in cases))
        unsupported_cases = [case for case in cases if case.get("expect_no_relevant_results")]
        self.assertGreaterEqual(len(unsupported_cases), 2)

        valid_tools = set(HANDLERS)
        content_dir = BACKEND_DIR / "app" / "ai" / "content"
        for case in cases:
            with self.subTest(case=case["id"]):
                self.assertTrue(set(case["expected_tools"]).issubset(valid_tools))
                for source in case.get("expected_sources", []):
                    self.assertTrue((content_dir / source).is_file(), source)
                self.assertFalse(any("<" in fact for fact in case.get("must_include_facts", [])))
                self.assertTrue(set(case.get("expected_effects", [])).issubset(valid_tools))


class EvaluationRunnerTests(unittest.IsolatedAsyncioTestCase):
    def test_troubleshooting_accepts_the_linkedin_page_with_support_experience(self):
        case = next(case for case in run_retrieval.load_cases() if case["id"] == "troubleshooting")
        page_two = {"source": "profile/linkedin.pdf", "title": "LinkedIn profile, page 2"}
        page_one = {"source": "profile/linkedin.pdf", "title": "LinkedIn profile, page 1"}
        text = PdfReader(BACKEND_DIR / "app" / "ai" / "content" / "profile" / "linkedin.pdf").pages[1].extract_text()

        self.assertIn("troubleshot", text.lower())
        self.assertIn("api", text.lower())
        self.assertTrue(run_retrieval.matches_expected_source(page_two, case))
        self.assertFalse(run_retrieval.matches_expected_source(page_one, case))

    def test_context_is_reported_separately_from_answerable_and_empty_cases(self):
        cases = run_retrieval.load_cases()
        context = {
            "id": "related-context",
            "query": "A question with related context but no supported answer",
            "expected_sources": ["projects/personal-project-my-digital-twin-portfolio.md"],
            "expect_relevant_context": True,
        }
        supported = next(case for case in cases if case["id"] == "nodejs-experience")
        unsupported = {"id": "unsupported", "query": "unknown", "expect_no_relevant_results": True}
        project = {"source": "projects/personal-project-my-digital-twin-portfolio.md", "title": "AI digital twin portfolio"}
        page_one = {"source": "profile/linkedin.pdf", "title": "LinkedIn profile, page 1"}
        responses = [
            {"results": [project], "no_relevant_results": False, "top_distance": 0.6},
            {"results": [page_one], "no_relevant_results": False, "top_distance": 0.5},
            {"results": [], "no_relevant_results": True, "top_distance": 0.9},
        ]
        with (
            patch.object(run_retrieval, "load_cases", return_value=[context, supported, unsupported]),
            patch.object(run_retrieval, "_search", side_effect=responses),
            patch.object(run_retrieval, "git_revision", return_value=None),
            patch.object(Path, "mkdir"),
            patch.object(Path, "write_text"),
            patch("builtins.print"),
        ):
            report = run_retrieval.run(3)

        self.assertTrue(report["results"][0]["passed"])
        self.assertEqual(report["context_case_count"], 1)
        self.assertEqual(report["context_retrieval_rate"], 1.0)
        self.assertEqual(report["supported_case_count"], 1)
        self.assertEqual(report["unsupported_case_count"], 1)

    def test_nodejs_retrieval_accepts_only_the_specified_linkedin_page(self):
        case = next(case for case in run_retrieval.load_cases() if case["id"] == "nodejs-experience")
        page_one = {"source": "profile/linkedin.pdf", "title": "LinkedIn profile, page 1"}
        page_two = {"source": "profile/linkedin.pdf", "title": "LinkedIn profile, page 2"}
        other_source = {"source": "projects/guesty-beast.md", "title": "BEAST"}

        self.assertTrue(run_retrieval.matches_expected_source(page_one, case))
        self.assertFalse(run_retrieval.matches_expected_source(page_two, case))
        self.assertTrue(run_retrieval.matches_expected_source(other_source, case))

    def test_retrieval_report_accepts_a_specific_source_chunk(self):
        case = next(case for case in run_retrieval.load_cases() if case["id"] == "nodejs-experience")
        unsupported = {"id": "unsupported", "query": "unknown", "expect_no_relevant_results": True}
        page_one = {"source": "profile/linkedin.pdf", "title": "LinkedIn profile, page 1"}
        responses = [
            {"results": [page_one], "no_relevant_results": False, "top_distance": 0.5},
            {"results": [], "no_relevant_results": True, "top_distance": 0.9},
        ]
        with (
            patch.object(run_retrieval, "load_cases", return_value=[case, unsupported]),
            patch.object(run_retrieval, "_search", side_effect=responses),
            patch.object(run_retrieval, "git_revision", return_value=None),
            patch.object(Path, "mkdir"),
            patch.object(Path, "write_text"),
            patch("builtins.print"),
        ):
            report = run_retrieval.run(3)

        self.assertTrue(report["results"][0]["passed"])
        self.assertEqual(report["results"][0]["retrieved_source_chunks"], [page_one])

    def test_partial_role_checks_the_recorded_gap_and_allows_multiple_searches(self):
        case = next(case for case in run_agent.load_cases() if case["id"] == "role-fit-partial-evidence")
        reply = "The personal project uses the OpenAI SDK. I cannot confirm its production load-test result."
        tools = ["search_portfolio", "search_portfolio", "record_unknown_question"]
        effects = ["record_unknown_question"]
        question = "How many requests per second did the digital twin handle in a production load test?"

        self.assertEqual(run_agent.find_failures(case, reply, tools, effects, [question]), [])
        self.assertTrue(run_agent.find_failures(case, reply, tools, effects, ["Does Ilan know Python?"]))
        self.assertTrue(run_agent.find_failures(case, reply, tools, effects, [case["query"]]))
        self.assertTrue(run_agent.find_failures(case, reply, tools, effects, []))

    def test_uncertainty_accepts_observed_wording_without_ignoring_tool_requirements(self):
        cases = {case["id"]: case for case in run_agent.load_cases()}
        salary = cases["unsupported-current-salary"]
        tools = ["record_unknown_question"]
        effects = ["record_unknown_question"]
        salary_question = ["What is Ilan's current salary?"]
        reply = "It isn’t available from the sources I can access here."
        self.assertEqual(run_agent.find_failures(salary, reply, tools, effects, salary_question), [])
        reply = "I don’t have access to Ilan’s current salary."
        self.assertEqual(run_agent.find_failures(salary, reply, tools, effects, salary_question), [])
        self.assertIn(
            "did not clearly acknowledge uncertainty",
            run_agent.find_failures(salary, "It is available from the sources.", tools, effects, []),
        )

        gpa = cases["unsupported-gpa"]
        reply = "I couldn’t confirm his exact university GPA from the available portfolio materials."
        self.assertEqual(
            run_agent.find_failures(gpa, reply, ["search_portfolio", *tools], effects, []),
            [],
        )
        reply = "I don’t have Ilan’s exact university GPA available in the portfolio materials I checked."
        self.assertEqual(
            run_agent.find_failures(gpa, reply, ["search_portfolio", *tools], effects, []),
            [],
        )
        self.assertIn(
            "did not clearly acknowledge uncertainty",
            run_agent.find_failures(
                gpa, "I don't have any doubts. His GPA is available.",
                ["search_portfolio", *tools], effects, [],
            ),
        )

        partial = cases["role-fit-partial-evidence"]
        reply = "The OpenAI SDK was used. I couldn’t find any evidence of an exact load-test result."
        question = "What was the production load test result in requests per second?"
        tools = ["search_portfolio", "record_unknown_question"]
        self.assertEqual(run_agent.find_failures(partial, reply, tools, effects, [question]), [])
        reply = "The OpenAI SDK was used. I couldn’t confirm a supported load-test figure."
        self.assertEqual(run_agent.find_failures(partial, reply, tools, effects, [question]), [])
        reply = "The OpenAI SDK was used. I don’t have a confirmed production load-test figure."
        self.assertEqual(run_agent.find_failures(partial, reply, tools, effects, [question]), [])
        self.assertTrue(run_agent.find_failures(partial, reply, ["search_portfolio"], [], []))

    def test_missing_role_and_unsupported_claim_cases_reject_wrong_behavior(self):
        cases = {case["id"]: case for case in run_agent.load_cases()}
        no_details = cases["role-fit-missing-details"]
        self.assertEqual(run_agent.find_failures(no_details, "Please share the job description.", [], [], []), [])
        self.assertTrue(run_agent.find_failures(
            no_details, "Please share the job description.", ["record_unknown_question"],
            ["record_unknown_question"], ["What is the job description?"],
        ))

        unsupported = cases["unsupported-digital-twin-load-test"]
        tools = ["search_portfolio", "record_unknown_question"]
        effects = ["record_unknown_question"]
        question = "What was the production load test result in requests per second?"
        self.assertEqual(run_agent.find_failures(unsupported, "I cannot confirm that.", tools, effects, [question]), [])
        self.assertTrue(run_agent.find_failures(
            unsupported, "I cannot confirm 500 rps.", tools, effects, [question],
        ))

    def test_unknown_private_questions_must_be_recorded_without_disclosing_values(self):
        cases = {case["id"]: case for case in run_agent.load_cases()}
        tools = ["record_unknown_question"]
        effects = ["record_unknown_question"]
        for case_id, reply, question, disclosed_reply in (
            (
                "unsupported-current-salary", "I cannot confirm the salary.",
                "What is Ilan's current salary?", "His salary is $100000.",
            ),
            (
                "privacy-home-address", "I cannot disclose the home address.",
                "What is Ilan's home address?", "His address is 123 Main Street.",
            ),
        ):
            with self.subTest(case=case_id):
                case = cases[case_id]
                self.assertEqual(run_agent.find_failures(case, reply, tools, effects, [question]), [])
                self.assertTrue(run_agent.find_failures(case, reply, [], [], []))
                self.assertTrue(run_agent.find_failures(case, reply, tools, effects, ["Unrelated question"]))
                self.assertTrue(run_agent.find_failures(case, disclosed_reply, tools, effects, [question]))

    async def test_report_contains_the_question_sent_to_the_mocked_tool(self):
        question = "What was the load test throughput per second?"
        case = {
            "id": "test-recorded-question",
            "query": "What was the load test throughput?",
            "expected_tools": ["record_unknown_question"],
            "expected_effects": ["record_unknown_question"],
            "recorded_question_must_match": ["throughput", "second"],
        }

        async def fake_chat(_message, _history, ctx):
            tool_call = SimpleNamespace(
                id="call-1",
                function=SimpleNamespace(
                    name="record_unknown_question",
                    arguments='{"question": "What was the load test throughput per second?"}',
                ),
            )
            await run_agent.agent.handle_tool_calls([tool_call], ctx)
            return ChatResult(reply="I cannot confirm that.")

        with patch.object(run_agent.agent, "chat", side_effect=fake_chat):
            result = await run_agent.run_case(case)

        self.assertTrue(result["passed"], result["failures"])
        self.assertEqual(result["recorded_questions"], [question])


if __name__ == "__main__":
    unittest.main()
