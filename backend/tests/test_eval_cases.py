import unittest
from pathlib import Path

import yaml

from app.ai.tools.registry import HANDLERS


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


if __name__ == "__main__":
    unittest.main()
