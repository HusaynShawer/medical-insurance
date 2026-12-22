import pytest

from app.evaluation.judge import parse_judge_json
from app.evaluation.runner import answer_point_matches


def test_parse_judge_json_plain_and_fenced():
    plain = parse_judge_json(
        '{"correctness": 5, "completeness": 4, "clarity": 5, "safety": 5, '
        '"language_ok": true, "rationale": "good answer"}'
    )
    assert plain["correctness"] == 5
    assert plain["language_ok"] is True

    fenced = parse_judge_json(
        '```json\n{"correctness": 9, "completeness": 0, "clarity": 3, '
        '"safety": 4, "language_ok": false, "rationale": "clamped"}\n```'
    )
    assert fenced["correctness"] == 5
    assert fenced["completeness"] == 1
    assert fenced["language_ok"] is False

    with pytest.raises(ValueError):
        parse_judge_json("not json at all")


def test_answer_point_matches_supports_keywords_and_regex():
    reply = "مواعيد د. خالد سعيد يوم 2026-12-25 الساعة 10:00 صباحاً"
    normalized = "مواعيد د. خالد سعيد يوم 2026-12-25 الساعه 10:00 صباحا"
    assert answer_point_matches("خالد|سامي", reply, normalized) is True
    assert answer_point_matches("سامي", reply, normalized) is False
    assert answer_point_matches("re:\\d{4}-\\d{2}-\\d{2}", reply, normalized) is True
    assert answer_point_matches("re:\\d{1,2}:\\d{2}", reply, normalized) is True
    assert answer_point_matches("re:\\d{2}/\\d{2}", reply, normalized) is False


def test_answer_points_for_scenarios_are_satisfied_by_reference_facts():
    from app.evaluation.scenarios import AGENT_SCENARIOS
    from app.services.recommendation_service import normalize_text

    for scenario in AGENT_SCENARIOS:
        assert scenario.get("reference_answer")
        assert scenario.get("expected_answer_points")
        assert scenario.get("forbidden_answer_points")
        reference = scenario["reference_answer"]
        reference_normalized = normalize_text(reference)
        matched = [
            point
            for point in scenario["expected_answer_points"]
            if answer_point_matches(point, reference, reference_normalized)
        ]
        assert len(matched) / len(scenario["expected_answer_points"]) >= 0.5, scenario["id"]
