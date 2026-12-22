from types import SimpleNamespace

import pytest
from google.generativeai import protos

from app.agent import gemini_agent
from app.agent.gemini_agent import (
    AgentConfigurationError,
    _prepare_history,
    run_agent_with_trace,
)
from app.config import get_settings


class FakeToolCallPart:
    def __init__(self, name, args):
        self.function_call = SimpleNamespace(name=name, args=args)


class FakeTextPart:
    def __init__(self, text):
        self.text = text


class FakeResponse:
    def __init__(self, parts, text=""):
        self.candidates = [SimpleNamespace(content=SimpleNamespace(parts=parts))]
        self.text = text


class FakeChat:
    def __init__(self, history):
        self.history = list(history)
        self.calls = []

    async def send_message_async(self, message):
        self.calls.append(message)
        if len(self.calls) == 1:
            return FakeResponse(
                parts=[
                    FakeToolCallPart(
                        "search_doctors",
                        {"national_id": "12345678901234", "symptom": "صداع"},
                    )
                ]
            )
        return FakeResponse(
            parts=[FakeTextPart("تم العثور على دكتور")],
            text="تم العثور على دكتور",
        )


class FakeModel:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.chat = None

    def start_chat(self, history):
        self.chat = FakeChat(history)
        return self.chat


def test_prepare_history_keeps_native_content_objects():
    user_content = protos.Content(
        role="user",
        parts=[protos.Part(text="عندي صداع")],
    )
    model_tool_call = protos.Content(
        role="model",
        parts=[
            protos.Part(
                function_call=protos.FunctionCall(
                    name="search_doctors",
                    args={"national_id": "12345678901234", "symptom": "صداع"},
                )
            )
        ],
    )
    prepared = _prepare_history([model_tool_call, user_content], max_turns=10)
    assert len(prepared) == 1
    assert prepared[0].role == "user"
    assert prepared[0].parts[0].text == "عندي صداع"


def test_prepare_history_trims_and_merges_dict_roles():
    history = [
        {"role": "model", "parts": [{"text": "leading model turn"}]},
        {"role": "user", "parts": [{"text": "u1"}]},
        {"role": "user", "parts": [{"text": "u2"}]},
        {"role": "model", "parts": [{"text": "m1"}]},
        {"role": "user", "parts": [{"text": "u3"}]},
    ]
    prepared = _prepare_history(history, max_turns=3)
    assert prepared[0]["role"] == "user"
    assert len(prepared) <= 3
    assert all(
        prepared[i]["role"] != prepared[i + 1]["role"]
        for i in range(len(prepared) - 1)
    )


async def test_run_agent_requires_gemini_api_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    try:
        with pytest.raises(AgentConfigurationError):
            await run_agent_with_trace("مرحبا", [], session=None)
    finally:
        get_settings.cache_clear()


async def test_run_agent_executes_tool_and_records_trace(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    get_settings.cache_clear()

    calls = []

    async def fake_search(national_id, symptom, session):
        calls.append((national_id, symptom, session))
        return {
            "specialization": "Neurology",
            "doctors": [{"id": 1, "name": "د. خالد سعيد"}],
        }

    monkeypatch.setattr(gemini_agent.genai, "configure", lambda **kwargs: None)
    monkeypatch.setattr(gemini_agent.genai, "GenerativeModel", FakeModel)
    monkeypatch.setattr(
        gemini_agent,
        "TOOL_EXECUTORS",
        {"search_doctors": fake_search},
    )

    try:
        marker_session = object()
        initial_history = [{"role": "user", "parts": [{"text": "مرحبا"}]}]
        reply, history, trace = await run_agent_with_trace(
            "عندي صداع",
            initial_history,
            session=marker_session,
        )
    finally:
        get_settings.cache_clear()

    assert reply == "تم العثور على دكتور"
    assert history == initial_history
    assert calls == [("12345678901234", "صداع", marker_session)]
    assert len(trace) == 1
    assert trace[0]["tool"] == "search_doctors"
    assert trace[0]["success"] is True
    assert trace[0]["result"]["specialization"] == "Neurology"
