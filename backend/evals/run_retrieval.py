import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.ai.tools.search_portfolio import MAX_COSINE_DISTANCE, MAX_RESULTS, _search  # noqa: E402


def load_cases() -> list[dict]:
    path = Path(__file__).with_name("cases.yaml")
    cases = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise ValueError(f"No evaluation cases found in {path}")
    return cases


def git_revision() -> str | None:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=REPO_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def run(top_k: int) -> dict:
    cases = [
        case for case in load_cases()
        if case.get("expected_sources") or case.get("expect_no_relevant_results")
    ]
    if not cases:
        raise ValueError("No retrieval cases found")

    results = []
    for case in cases:
        response = _search(case["query"], top_k)
        found_sources = [result["source"] for result in response["results"]]
        expected = case.get("expected_sources", [])
        if case.get("expect_no_relevant_results"):
            passed = response["no_relevant_results"]
        else:
            passed = (
                not response["no_relevant_results"]
                and any(source in found_sources for source in expected)
            )
        results.append({
            "id": case["id"],
            "expected_sources": expected,
            "retrieved_sources": found_sources,
            "top_distance": response["top_distance"],
            "no_relevant_results": response["no_relevant_results"],
            "passed": passed,
        })

    passed = sum(result["passed"] for result in results)
    supported_results = [result for result in results if result["expected_sources"]]
    unsupported_results = [result for result in results if not result["expected_sources"]]
    supported_passed = sum(result["passed"] for result in supported_results)
    unsupported_passed = sum(result["passed"] for result in unsupported_results)
    report = {
        "kind": "retrieval",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "git_revision": git_revision(),
        "collection": "twin",
        "top_k": top_k,
        "max_cosine_distance": MAX_COSINE_DISTANCE,
        "case_count": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "pass_rate": round(passed / len(results), 4),
        "supported_case_count": len(supported_results),
        "recall_at_k": round(supported_passed / len(supported_results), 4),
        "unsupported_case_count": len(unsupported_results),
        "unsupported_rejection_rate": round(
            unsupported_passed / len(unsupported_results), 4
        ) if unsupported_results else None,
        "results": results,
    }

    output_dir = Path(__file__).with_name("results")
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / f"retrieval-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"Retrieval checks: {passed}/{len(results)} ({report['pass_rate']:.1%}); "
        f"Recall@{top_k}: {supported_passed}/{len(supported_results)} "
        f"({report['recall_at_k']:.1%}); unsupported rejection: "
        f"{unsupported_passed}/{len(unsupported_results)} "
        f"({report['unsupported_rejection_rate']:.1%})"
    )
    for result in results:
        status = "PASS" if result["passed"] else "FAIL"
        detail = ", ".join(result["retrieved_sources"]) or "(no relevant results)"
        print(f"{status} {result['id']}: {detail} (distance={result['top_distance']})")
    print(f"Saved results: {output_path.relative_to(BACKEND_DIR)}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Chroma source retrieval without an LLM call.")
    parser.add_argument("--top-k", type=int, default=MAX_RESULTS)
    args = parser.parse_args()
    if args.top_k < 1:
        parser.error("--top-k must be at least 1")
    report = run(args.top_k)
    raise SystemExit(1 if report["failed"] else 0)


if __name__ == "__main__":
    main()
