import argparse
import asyncio
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app.evaluation.runner import (  # noqa: E402
    DEFAULT_OUTPUT_DIR,
    run_live_benchmark,
    run_offline_benchmark,
)


def _print_summary(payload: dict, written: bool) -> None:
    classification = payload.get("classification")
    if classification:
        print(
            "Symptom classification: "
            f"{classification['correct']}/{classification['total']} "
            f"(accuracy={classification['accuracy']:.2%}, macro_f1={classification['macro_f1']:.4f})"
        )
    agent = payload.get("agent")
    if agent:
        print(
            "Agent benchmark: "
            f"{agent['passed']}/{agent['total_scenarios']} scenarios passed "
            f"(success_rate={agent['success_rate']:.2%}, "
            f"tool_recall={agent['tool_recall_avg']:.2%}, "
            f"avg_answer_score={agent.get('avg_answer_score', 0)}, "
            f"avg_latency={agent['avg_latency_ms']} ms)"
        )
    if written:
        print(f"Report written to {DEFAULT_OUTPUT_DIR}/report.md and report.json")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate symptom classification and the Gemini booking agent."
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Run only the offline symptom classification benchmark (default).",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Run live Gemini agent scenarios (needs GEMINI_API_KEY and seeded DB).",
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory where report.md and report.json are written.",
    )
    parser.add_argument(
        "--no-write",
        action="store_true",
        help="Do not write report files.",
    )
    parser.add_argument(
        "--no-judge",
        action="store_true",
        help="Disable Gemini answer-quality judging in live mode.",
    )
    args = parser.parse_args()

    write = not args.no_write
    if args.live:
        payload = asyncio.run(
            run_live_benchmark(
                output_dir=args.output_dir,
                write=write,
                use_judge=not args.no_judge,
            )
        )
    else:
        payload = run_offline_benchmark(output_dir=args.output_dir, write=write)
    _print_summary(payload, write)


if __name__ == "__main__":
    main()
