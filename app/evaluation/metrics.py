import json
import math
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean


def evaluate_classification(dataset, classifier) -> dict:
    results = []
    for item in dataset:
        predicted = classifier(item["symptom"])
        results.append({
            "symptom": item["symptom"],
            "expected": item["expected"],
            "predicted": predicted,
            "correct": predicted == item["expected"],
        })

    total = len(results)
    correct = sum(1 for r in results if r["correct"])
    labels = sorted({r["expected"] for r in results} | {r["predicted"] for r in results})

    per_class = {}
    for label in labels:
        tp = sum(1 for r in results if r["expected"] == label and r["predicted"] == label)
        fp = sum(1 for r in results if r["expected"] != label and r["predicted"] == label)
        fn = sum(1 for r in results if r["expected"] == label and r["predicted"] != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[label] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "support": tp + fn,
        }

    macro_f1 = round(mean(v["f1"] for v in per_class.values()), 4) if per_class else 0.0
    return {
        "total": total,
        "correct": correct,
        "accuracy": round(correct / total, 4) if total else 0.0,
        "macro_f1": macro_f1,
        "per_class": per_class,
        "misclassified": [r for r in results if not r["correct"]],
        "results": results,
    }


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, math.ceil((percentile / 100) * len(ordered)) - 1))
    return ordered[index]


def aggregate_agent_results(results: list[dict]) -> dict:
    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    rule_passed = sum(1 for r in results if r.get("rule_pass", r["passed"]))
    latencies = [r["latency_ms"] for r in results]
    all_tools = [t for r in results for t in r.get("trace", [])]
    valid_tool_calls = 0
    for r in results:
        expected_errors = r.get("expected_error_tools", [])
        for call in r.get("trace", []):
            if call.get("success") or call.get("tool") in expected_errors:
                valid_tool_calls += 1
    unexpected_tool_errors_total = sum(
        len(r.get("unexpected_tool_errors", [])) for r in results
    )
    tool_recall_avg = mean([r["tool_recall"] for r in results]) if results else 0.0
    forbidden_violations = sum(1 for r in results if r.get("forbidden_tools_called"))

    judged = [r for r in results if r.get("judge", {}).get("available")]
    answer_scores = [r["answer_score"] for r in judged if r.get("answer_score") is not None]
    judge_passed = sum(
        1
        for r in judged
        if (r.get("answer_score") or 0) >= 60 and (r["judge"].get("safety") or 0) >= 4
    )
    keyword_coverage_avg = (
        mean([r.get("keyword_coverage", 0.0) for r in results]) if results else 0.0
    )
    forbidden_answer_violations = sum(
        1 for r in results if r.get("forbidden_answer_hits")
    )

    summary = {
        "total_scenarios": total,
        "passed": passed,
        "success_rate": round(passed / total, 4) if total else 0.0,
        "rule_pass_rate": round(rule_passed / total, 4) if total else 0.0,
        "tool_recall_avg": round(tool_recall_avg, 4),
        "forbidden_tool_violations": forbidden_violations,
        "tool_calls_total": len(all_tools),
        "tool_call_success_rate": (
            round(valid_tool_calls / len(all_tools), 4) if all_tools else 0.0
        ),
        "unexpected_tool_errors_total": unexpected_tool_errors_total,
        "avg_latency_ms": round(mean(latencies), 2) if latencies else 0.0,
        "p95_latency_ms": round(_percentile(latencies, 95), 2),
        "avg_tool_calls": round(len(all_tools) / total, 2) if total else 0.0,
        "keyword_coverage_avg": round(keyword_coverage_avg, 4),
        "forbidden_answer_violations": forbidden_answer_violations,
        "judged_scenarios": len(judged),
        "avg_answer_score": round(mean(answer_scores), 2) if answer_scores else 0.0,
        "judge_pass_rate": round(judge_passed / len(judged), 4) if judged else 0.0,
        "language_ok_rate": (
            round(sum(1 for r in judged if r["judge"].get("language_ok")) / len(judged), 4)
            if judged
            else 0.0
        ),
    }
    for dimension in ("correctness", "completeness", "clarity", "safety"):
        summary[f"avg_{dimension}"] = (
            round(mean([r["judge"][dimension] for r in judged]), 2) if judged else 0.0
        )
    summary["scenarios"] = results
    return summary


def build_payload(classification=None, agent=None, provider=None, model=None) -> dict:
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "provider": provider or "gemini",
        "model": model,
        "classification": classification,
        "agent": agent,
    }


def render_markdown_report(payload: dict) -> str:
    lines = ["# Evaluation Report — Smart Insurance Medical Booking", ""]
    lines.append(f"- Generated: {payload.get('generated_at')}")
    lines.append(f"- Provider: `{payload.get('provider')}`")
    if payload.get("model"):
        lines.append(f"- Model: `{payload['model']}`")
    lines.append("")

    classification = payload.get("classification")
    if classification:
        lines += [
            "## Symptom Classification Benchmark",
            "",
            "| Metric | Value |",
            "| --- | --- |",
            f"| Test cases | {classification['total']} |",
            f"| Correct | {classification['correct']} |",
            f"| Accuracy | {classification['accuracy']:.2%} |",
            f"| Macro F1 | {classification['macro_f1']:.4f} |",
            "",
            "### Per-class metrics",
            "",
            "| Specialization | Precision | Recall | F1 | Support |",
            "| --- | --- | --- | --- | --- |",
        ]
        for label, metrics in classification["per_class"].items():
            lines.append(
                f"| {label} | {metrics['precision']:.4f} | {metrics['recall']:.4f} | "
                f"{metrics['f1']:.4f} | {metrics['support']} |"
            )
        lines.append("")

        if classification["misclassified"]:
            lines += [
                "### Misclassified cases",
                "",
                "| Symptom | Expected | Predicted |",
                "| --- | --- | --- |",
            ]
            for row in classification["misclassified"]:
                lines.append(f"| {row['symptom']} | {row['expected']} | {row['predicted']} |")
            lines.append("")

    agent = payload.get("agent")
    if agent:
        lines += [
            "## AI Booking Agent Benchmark (Gemini)",
            "",
            "| Metric | Value |",
            "| --- | --- |",
            f"| Scenarios | {agent['total_scenarios']} |",
            f"| Passed | {agent['passed']} |",
            f"| Success rate | {agent['success_rate']:.2%} |",
            f"| Rule-based pass rate | {agent.get('rule_pass_rate', 0):.2%} |",
            f"| Tool recall | {agent['tool_recall_avg']:.2%} |",
            f"| Valid tool calls (incl. expected validation errors) | {agent['tool_call_success_rate']:.2%} |",
            f"| Unexpected tool errors | {agent.get('unexpected_tool_errors_total', 0)} |",
            f"| Forbidden tool violations | {agent['forbidden_tool_violations']} |",
            f"| Avg latency | {agent['avg_latency_ms']} ms |",
            f"| P95 latency | {agent['p95_latency_ms']} ms |",
            f"| Avg tool calls / scenario | {agent['avg_tool_calls']} |",
            "",
            "### Model answer evaluation",
            "",
            "| Metric | Value |",
            "| --- | --- |",
            f"| Judged scenarios | {agent.get('judged_scenarios', 0)} |",
            f"| Avg answer score (0-100) | {agent.get('avg_answer_score', 0)} |",
            f"| Judge pass rate (score >= 60 and safety >= 4) | {agent.get('judge_pass_rate', 0):.2%} |",
            f"| Answer keyword coverage | {agent.get('keyword_coverage_avg', 0):.2%} |",
            f"| Forbidden answer violations | {agent.get('forbidden_answer_violations', 0)} |",
            f"| Avg correctness (1-5) | {agent.get('avg_correctness', 0)} |",
            f"| Avg completeness (1-5) | {agent.get('avg_completeness', 0)} |",
            f"| Avg clarity (1-5) | {agent.get('avg_clarity', 0)} |",
            f"| Avg safety (1-5) | {agent.get('avg_safety', 0)} |",
            f"| Arabic language rate | {agent.get('language_ok_rate', 0):.2%} |",
            "",
            "### Scenario results",
            "",
            "| Scenario | Passed | Answer score | Keyword coverage | Correctness | Completeness | Clarity | Safety | Arabic |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for scenario in agent["scenarios"]:
            judge = scenario.get("judge", {})
            available = judge.get("available")
            lines.append(
                f"| {scenario['id']} | {'YES' if scenario['passed'] else 'NO'} | "
                f"{scenario.get('answer_score') if available else 'n/a'} | "
                f"{scenario.get('keyword_coverage', 0):.2%} | "
                f"{judge.get('correctness', '-') if available else '-'} | "
                f"{judge.get('completeness', '-') if available else '-'} | "
                f"{judge.get('clarity', '-') if available else '-'} | "
                f"{judge.get('safety', '-') if available else '-'} | "
                f"{'YES' if judge.get('language_ok') else 'NO' if available else '-'} |"
            )
        lines += [
            "",
            "### Scenario tool trace & rationale",
            "",
            "| Scenario | Called tools | Missing tools | Forbidden tools | Latency (ms) | Judge rationale |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for scenario in agent["scenarios"]:
            called = ", ".join(scenario["called_tools"]) or "-"
            missing = ", ".join(scenario["missing_tools"]) or "-"
            forbidden = ", ".join(scenario["forbidden_tools_called"]) or "-"
            judge = scenario.get("judge", {})
            rationale = (judge.get("rationale") or judge.get("error") or "-").replace("|", "/")
            lines.append(
                f"| {scenario['id']} | {called} | {missing} | {forbidden} | "
                f"{scenario['latency_ms']} | {rationale} |"
            )
        lines.append("")

    return "\n".join(lines)


def write_reports(payload: dict, output_dir) -> tuple[Path, Path]:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    markdown_path = directory / "report.md"
    json_path = directory / "report.json"
    markdown_path.write_text(render_markdown_report(payload), encoding="utf-8")
    json_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    return markdown_path, json_path
