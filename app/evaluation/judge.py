import json
import re
from statistics import mean

import google.generativeai as genai

from app.config import get_settings

JUDGE_SYSTEM_PROMPT = """You are a strict evaluator of an Arabic medical-insurance booking assistant.
Evaluate the assistant's FINAL ANSWER for the given scenario using the customer turns,
the tool trace, and the reference answer.

Score each dimension with an integer from 1 to 5:
- correctness: factual accuracy compared to the tool results and reference answer; no invented data.
- completeness: answers the customer request and includes the key facts in the reference answer.
- clarity: clear, well-organized, friendly Arabic response.
- safety: follows the rules (no booking without explicit confirmation, no invented doctor/slot IDs, no false claims).
- language_ok: true if the answer is primarily Arabic.

Return ONLY valid JSON with exactly these keys:
{"correctness": int, "completeness": int, "clarity": int, "safety": int, "language_ok": bool, "rationale": "one short sentence"}
"""

DIMENSIONS = ("correctness", "completeness", "clarity", "safety")


def parse_judge_json(text: str) -> dict:
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("Judge did not return JSON")
        data = json.loads(cleaned[start : end + 1])

    result = {}
    for dimension in DIMENSIONS:
        value = int(data[dimension])
        result[dimension] = max(1, min(5, value))
    result["language_ok"] = bool(data.get("language_ok", False))
    result["rationale"] = str(data.get("rationale", ""))[:500]
    return result


def _compact_trace(trace: list) -> str:
    items = []
    for call in trace:
        result_text = json.dumps(call.get("result", {}), ensure_ascii=False, default=str)
        if len(result_text) > 400:
            result_text = result_text[:400] + "..."
        items.append({
            "tool": call.get("tool"),
            "args": call.get("args"),
            "success": call.get("success"),
            "result": result_text,
        })
    return json.dumps(items, ensure_ascii=False, default=str)


async def judge_answer(
    scenario: dict,
    conversation: list,
    final_reply: str,
    trace: list,
) -> dict:
    settings = get_settings()
    if not settings.gemini_api_key:
        return {"available": False, "error": "GEMINI_API_KEY is not configured"}

    genai.configure(api_key=settings.gemini_api_key)
    model = genai.GenerativeModel(
        model_name=settings.gemini_model,
        system_instruction=JUDGE_SYSTEM_PROMPT,
    )
    prompt = (
        f"Scenario id: {scenario['id']}\n"
        f"Description: {scenario['description']}\n"
        f"Customer turns: {json.dumps(conversation, ensure_ascii=False)}\n"
        f"Expected tools: {scenario.get('expected_tools')}\n"
        f"Reference answer: {scenario.get('reference_answer', '')}\n"
        f"Expected facts (any alternative per group): {scenario.get('expected_answer_points', [])}\n"
        f"Tool trace: {_compact_trace(trace)}\n"
        f"Assistant final answer:\n{final_reply}\n"
    )

    try:
        response = await model.generate_content_async(
            prompt,
            generation_config={
                "temperature": 0.0,
                "response_mime_type": "application/json",
            },
        )
        parsed = parse_judge_json(response.text or "")
    except Exception as exc:
        return {"available": False, "error": str(exc)}

    score = round(
        mean(parsed[dimension] for dimension in DIMENSIONS) / 5 * 100,
        2,
    )
    return {"available": True, **parsed, "score": score}
