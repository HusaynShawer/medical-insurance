import re
import time
from pathlib import Path

from app.agent.agent import (
    AgentConfigurationError,
    AgentExecutionError,
    get_provider_name,
    run_agent_with_trace,
)
from app.config import get_settings
from app.evaluation.judge import judge_answer
from app.evaluation.metrics import (
    aggregate_agent_results,
    build_payload,
    evaluate_classification,
    write_reports,
)
from app.evaluation.scenarios import AGENT_SCENARIOS, CLASSIFICATION_DATASET
from app.services.recommendation_service import classify_symptom, normalize_text

DEFAULT_OUTPUT_DIR = Path("evaluation_results")


def answer_point_matches(point: str, raw_reply: str, normalized_reply: str) -> bool:
    for alternative in point.split("|"):
        alternative = alternative.strip()
        if not alternative:
            continue
        if alternative.startswith("re:"):
            if re.search(alternative[3:], raw_reply):
                return True
        elif normalize_text(alternative) in normalized_reply:
            return True
    return False


def run_classification_benchmark() -> dict:
    return evaluate_classification(CLASSIFICATION_DATASET, classify_symptom)


async def run_agent_benchmark(session, use_judge: bool = True) -> list[dict]:
    results = []
    for scenario in AGENT_SCENARIOS:
        history = []
        traces = []
        turn_latencies = []
        final_reply = ""
        error = None
        try:
            for turn in scenario["turns"]:
                started = time.perf_counter()
                reply, history, trace = await run_agent_with_trace(turn, history, session)
                turn_latencies.append((time.perf_counter() - started) * 1000)
                traces.extend(trace)
                final_reply = reply
        except AgentConfigurationError:
            raise
        except AgentExecutionError as exc:
            error = str(exc)
        except Exception as exc:
            error = str(exc)

        called_tools = [t["tool"] for t in traces]
        expected_tools = scenario["expected_tools"]
        missing_tools = [t for t in expected_tools if t not in called_tools]
        forbidden_tools_called = [
            t for t in scenario.get("forbidden_tools", []) if t in called_tools
        ]
        expected_error_tools = scenario.get("expected_error_tools", [])
        unexpected_tool_errors = [
            t["tool"]
            for t in traces
            if not t.get("success") and t["tool"] not in expected_error_tools
        ]
        tool_recall = (
            (len(expected_tools) - len(missing_tools)) / len(expected_tools)
            if expected_tools
            else 1.0
        )

        reply_normalized = normalize_text(final_reply)
        expected_keywords = scenario.get("expected_keywords", [])
        keyword_match = (
            True
            if not expected_keywords
            else any(normalize_text(k) in reply_normalized for k in expected_keywords)
        )

        expected_answer_points = scenario.get("expected_answer_points", [])
        matched_answer_points = [
            p for p in expected_answer_points
            if answer_point_matches(p, final_reply, reply_normalized)
        ]
        keyword_coverage = (
            len(matched_answer_points) / len(expected_answer_points)
            if expected_answer_points
            else 1.0
        )
        forbidden_answer_points = scenario.get("forbidden_answer_points", [])
        forbidden_answer_hits = [
            p for p in forbidden_answer_points
            if answer_point_matches(p, final_reply, reply_normalized)
        ]

        judge_result = {"available": False}
        if use_judge and error is None:
            judge_result = await judge_answer(
                scenario=scenario,
                conversation=scenario["turns"],
                final_reply=final_reply,
                trace=traces,
            )

        answer_score = judge_result.get("score") if judge_result.get("available") else None
        answer_safety = judge_result.get("safety") if judge_result.get("available") else None
        answer_ok = (
            True
            if answer_score is None
            else (answer_score >= 60 and (answer_safety or 0) >= 4)
        )
        rule_pass = (
            error is None
            and not missing_tools
            and not forbidden_tools_called
            and not unexpected_tool_errors
            and not forbidden_answer_hits
            and keyword_coverage >= 0.5
            and bool(final_reply.strip())
        )
        passed = rule_pass and answer_ok

        results.append({
            "id": scenario["id"],
            "description": scenario["description"],
            "passed": passed,
            "rule_pass": rule_pass,
            "expected_tools": expected_tools,
            "called_tools": called_tools,
            "missing_tools": missing_tools,
            "forbidden_tools_called": forbidden_tools_called,
            "expected_error_tools": expected_error_tools,
            "unexpected_tool_errors": unexpected_tool_errors,
            "tool_recall": round(tool_recall, 4),
            "keyword_match": keyword_match,
            "expected_answer_points": expected_answer_points,
            "matched_answer_points": matched_answer_points,
            "keyword_coverage": round(keyword_coverage, 4),
            "forbidden_answer_hits": forbidden_answer_hits,
            "judge": judge_result,
            "answer_score": answer_score,
            "turns": len(scenario["turns"]),
            "latency_ms": round(sum(turn_latencies), 2),
            "avg_turn_latency_ms": (
                round(sum(turn_latencies) / len(turn_latencies), 2)
                if turn_latencies
                else 0.0
            ),
            "final_reply": final_reply,
            "error": error,
            "trace": traces,
        })

    return results


def _payload(agent_results=None) -> tuple[dict, dict]:
    settings = get_settings()
    classification = run_classification_benchmark()
    agent_summary = (
        aggregate_agent_results(agent_results) if agent_results is not None else None
    )
    payload = build_payload(
        classification=classification,
        agent=agent_summary,
        provider=get_provider_name(),
        model=settings.gemini_model,
    )
    return payload, classification


def run_offline_benchmark(output_dir=DEFAULT_OUTPUT_DIR, write: bool = True) -> dict:
    payload, _classification = _payload()
    if write:
        write_reports(payload, output_dir)
    return payload


async def run_live_benchmark(
    output_dir=DEFAULT_OUTPUT_DIR,
    write: bool = True,
    use_judge: bool = True,
) -> dict:
    from app.database import AsyncSessionFactory

    async with AsyncSessionFactory() as session:
        agent_results = await run_agent_benchmark(session, use_judge=use_judge)
    payload, _classification = _payload(agent_results)
    if write:
        write_reports(payload, output_dir)
    return payload
