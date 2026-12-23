"""Live smoke-test script verifying ChronoGraph API health, stats, and optional GraphRAG queries."""

import argparse
import json
import sys
from pathlib import Path

import httpx


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify a running ChronoGraph backend.")
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
        help="Base URL of the ChronoGraph FastAPI backend.",
    )
    parser.add_argument(
        "--run-questions",
        action="store_true",
        help="Run sample_questions.json against POST /api/investigations/query (requires seeded Neo4j).",
    )
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    with httpx.Client(timeout=15.0) as client:
        health_resp = client.get(f"{base}/api/health")
        health_resp.raise_for_status()
        health = health_resp.json()
        print("Health:", json.dumps(health, indent=2))

        stats_resp = client.get(f"{base}/api/dashboard/stats")
        stats_resp.raise_for_status()
        stats = stats_resp.json()
        print("Dashboard Stats:", json.dumps(stats, indent=2))

        if args.run_questions:
            if health["components"]["neo4j"]["status"] != "healthy":
                print(
                    "ERROR: Neo4j is not healthy; seed Neo4j before running --run-questions.",
                    file=sys.stderr,
                )
                return 1
            q_path = Path(__file__).resolve().parents[1] / "data" / "sample" / "sample_questions.json"
            questions = json.loads(q_path.read_text(encoding="utf-8"))["questions"]
            for q in questions:
                resp = client.post(
                    f"{base}/api/investigations/query",
                    json={"question": q["question"], "use_llm": True, "include_semantic": True},
                )
                resp.raise_for_status()
                body = resp.json()
                print(f"[{q['id']}] status={body['status']} docs={body['source_documents']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
