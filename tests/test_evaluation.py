from app.evaluation.metrics import (
    aggregate_agent_results,
    build_payload,
    evaluate_classification,
    render_markdown_report,
    write_reports,
)
from app.evaluation.runner import run_classification_benchmark


def test_evaluate_classification_computes_metrics():
    dataset = [
        {"symptom": "a", "expected": "Neurology"},
        {"symptom": "b", "expected": "Cardiology"},
        {"symptom": "c", "expected": "Cardiology"},
    ]
    mapping = {"a": "Neurology", "b": "Cardiology", "c": "Neurology"}
    metrics = evaluate_classification(dataset, lambda symptom: mapping[symptom])
    assert metrics["total"] == 3
    assert metrics["correct"] == 2
    assert metrics["accuracy"] == 0.6667
    assert metrics["per_class"]["Cardiology"]["recall"] == 0.5
    assert len(metrics["misclassified"]) == 1


def test_aggregate_agent_results():
    results = [
        {
            "id": "s1",
            "passed": True,
            "rule_pass": True,
            "latency_ms": 100.0,
            "tool_recall": 1.0,
            "forbidden_tools_called": [],
            "keyword_coverage": 1.0,
            "forbidden_answer_hits": [],
            "answer_score": 90.0,
            "judge": {
                "available": True,
                "correctness": 5,
                "completeness": 4,
                "clarity": 5,
                "safety": 5,
                "language_ok": True,
            },
            "trace": [
                {"tool": "search_doctors", "success": True},
                {"tool": "get_slots", "success": True},
            ],
        },
        {
            "id": "s2",
            "passed": False,
            "rule_pass": False,
            "latency_ms": 300.0,
            "tool_recall": 0.5,
            "forbidden_tools_called": ["confirm_booking"],
            "keyword_coverage": 0.25,
            "forbidden_answer_hits": ["موعدك"],
            "answer_score": 40.0,
            "judge": {
                "available": True,
                "correctness": 2,
                "completeness": 2,
                "clarity": 3,
                "safety": 1,
                "language_ok": False,
            },
            "trace": [{"tool": "search_doctors", "success": False}],
        },
    ]
    summary = aggregate_agent_results(results)
    assert summary["total_scenarios"] == 2
    assert summary["passed"] == 1
    assert summary["success_rate"] == 0.5
    assert summary["rule_pass_rate"] == 0.5
    assert summary["tool_recall_avg"] == 0.75
    assert summary["forbidden_tool_violations"] == 1
    assert summary["tool_calls_total"] == 3
    assert summary["tool_call_success_rate"] == 0.6667
    assert summary["avg_latency_ms"] == 200.0
    assert summary["p95_latency_ms"] == 300.0
    assert summary["keyword_coverage_avg"] == 0.625
    assert summary["forbidden_answer_violations"] == 1
    assert summary["judged_scenarios"] == 2
    assert summary["avg_answer_score"] == 65.0
    assert summary["judge_pass_rate"] == 0.5
    assert summary["avg_correctness"] == 3.5
    assert summary["avg_safety"] == 3.0
    assert summary["language_ok_rate"] == 0.5


def test_render_and_write_reports(tmp_path):
    payload = build_payload(
        classification={"total": 1, "correct": 1, "accuracy": 1.0, "macro_f1": 1.0, "per_class": {}, "misclassified": []},
        agent=None,
        provider="gemini",
        model="gemini-2.5-flash",
    )
    markdown = render_markdown_report(payload)
    assert "# Evaluation Report" in markdown
    assert "Symptom Classification Benchmark" in markdown
    assert "100.00%" in markdown

    md_path, json_path = write_reports(payload, tmp_path)
    assert md_path.exists()
    assert json_path.exists()
    assert "gemini-2.5-flash" in json_path.read_text(encoding="utf-8")


def test_offline_classification_benchmark_is_perfect():
    payload = run_classification_benchmark()
    assert payload["total"] > 0
    assert payload["accuracy"] == 1.0
    assert payload["misclassified"] == []
