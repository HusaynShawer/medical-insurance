import inspect
import json
import time

import google.generativeai as genai
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.functions import TOOL_EXECUTORS
from app.agent.tools import booking_tools
from app.config import get_settings

SYSTEM_PROMPT = """أنت مساعد حجز طبي ذكي لنظام تأمين صحي.
مهمتك مساعدة العملاء في حجز مواعيد مع الأطباء بطريقة ودية واحترافية.

اتبع هذا التسلسل دائماً:
1. اسأل عن الرقم القومي أولاً إذا لم يذكره العميل (14 رقم)
2. اسأل عن الأعراض أو سبب الزيارة
3. استخدم search_doctors بالرقم القومي والعرض — الأداة تتحقق من التأمين
   وتختار التخصص المناسب وتجيب أطباء مدينة العميل داخل شبكته
4. اعرض قائمة الأطباء مرقمة مع اسم الدكتور ومعرفه والتخصص والمدينة
5. اسأل العميل أي دكتور يفضل
6. استخدم get_slots بمعرف الدكتور المختار (doctor_id)
7. اعرض المواعيد المتاحة مرقمة مع معرف الموعد والتاريخ والوقت
8. اسأل العميل أي موعد يناسبه
9. اطلب تأكيداً صريحاً قبل الحجز
10. بعد موافقة العميل الصريحة فقط استخدم confirm_booking
    بالرقم القومي ومعرف الدكتور ومعرف الموعد بالضبط

قواعد مهمة:
- تكلم بالعربية دائماً
- لا تخترع أرقام دكتور أو موعد أو بيانات غير موجودة في نتائج الأدوات
- لا تحجز أبداً بدون موافقة صريحة من العميل على الدكتور والموعد
- لو رجعت الأداة خطأ (مثل عدم وجود بوليصة أو عميل أو مواعيد)
  اشرح السبب للعميل بلطف ولا تكرر نفس الأداة بنفس البيانات
- لو مفيش أطباء في التخصص المطلوب، اقترح مراجعة العرض أو اختيار تخصص آخر
- لو مفيش مواعيد للدكتور، اقترح دكتور آخر من القائمة
- بعد نجاح الحجز اعرض رقم الحجز والتاريخ والوقت واسم الدكتور
- كن ودياً ومحترفاً ومختصراً"""


class AgentConfigurationError(RuntimeError):
    pass


class AgentExecutionError(RuntimeError):
    pass


def _configure_gemini():
    settings = get_settings()
    if not settings.gemini_api_key:
        raise AgentConfigurationError(
            "GEMINI_API_KEY is not configured. Add it to your .env file."
        )
    genai.configure(api_key=settings.gemini_api_key)
    return settings


def _json_safe(value):
    return json.loads(json.dumps(value, ensure_ascii=False, default=str))


def _has_function_call(response) -> bool:
    try:
        parts = response.candidates[0].content.parts
        return any(
            hasattr(p, "function_call") and getattr(p.function_call, "name", None)
            for p in parts
        )
    except (IndexError, AttributeError):
        return False


def _turn_role(turn):
    if isinstance(turn, dict):
        return turn.get("role")
    return getattr(turn, "role", None)


def _turn_parts(turn):
    if isinstance(turn, dict):
        return turn.get("parts") or []
    return getattr(turn, "parts", None) or []


def _prepare_history(history: list, max_turns: int) -> list:
    cleaned = []
    for turn in history or []:
        role = _turn_role(turn)
        parts = _turn_parts(turn)
        if role not in ("user", "model") or not parts:
            continue

        if isinstance(turn, dict):
            if cleaned and isinstance(cleaned[-1], dict) and cleaned[-1]["role"] == role:
                cleaned[-1] = {
                    "role": role,
                    "parts": [*cleaned[-1]["parts"], *parts],
                }
            else:
                cleaned.append({"role": role, "parts": list(parts)})
        else:
            cleaned.append(turn)

    cleaned = cleaned[-max_turns:] if max_turns > 0 else cleaned
    while cleaned and _turn_role(cleaned[0]) != "user":
        cleaned.pop(0)
    return cleaned


async def _execute_tool(fn_name: str, fn_args: dict, session: AsyncSession) -> dict:
    executor = TOOL_EXECUTORS.get(fn_name)
    if not executor:
        return {"error": f"Tool {fn_name} not found"}
    try:
        if "session" in inspect.signature(executor).parameters:
            result = await executor(**fn_args, session=session)
        else:
            result = await executor(**fn_args)
        return _json_safe(result)
    except Exception as exc:
        return {"error": f"Tool {fn_name} failed: {exc}"}


async def run_agent_with_trace(
    message: str,
    history: list,
    session: AsyncSession,
) -> tuple[str, list, list]:
    settings = _configure_gemini()
    model = genai.GenerativeModel(
        model_name=settings.gemini_model,
        tools=[booking_tools],
        system_instruction=SYSTEM_PROMPT,
    )
    chat = model.start_chat(history=_prepare_history(history, settings.max_history_turns))
    trace: list[dict] = []

    try:
        response = await chat.send_message_async(message)
        iterations = 0
        while _has_function_call(response):
            iterations += 1
            if iterations > settings.max_tool_iterations:
                raise AgentExecutionError(
                    f"Tool loop exceeded {settings.max_tool_iterations} iterations"
                )

            parts = response.candidates[0].content.parts
            tool_responses = []
            for part in parts:
                if not (hasattr(part, "function_call") and getattr(part.function_call, "name", None)):
                    continue

                fn_name = part.function_call.name
                fn_args = dict(part.function_call.args)
                started = time.perf_counter()
                fn_result = await _execute_tool(fn_name, fn_args, session)
                latency_ms = round((time.perf_counter() - started) * 1000, 2)

                trace.append({
                    "tool": fn_name,
                    "args": _json_safe(fn_args),
                    "result": fn_result,
                    "latency_ms": latency_ms,
                    "success": "error" not in fn_result,
                })
                tool_responses.append({
                    "function_response": {
                        "name": fn_name,
                        "response": fn_result,
                    }
                })

            response = await chat.send_message_async(tool_responses)
    except (AgentConfigurationError, AgentExecutionError):
        raise
    except Exception as exc:
        raise AgentExecutionError(f"Gemini agent failed: {exc}") from exc

    try:
        reply = response.text or ""
    except Exception:
        reply = ""
    if not reply.strip():
        reply = "عذراً، لم أتمكن من إنشاء رد الآن. من فضلك حاول مرة أخرى."
    return reply, list(chat.history), trace


async def run_agent(
    message: str,
    history: list,
    session: AsyncSession,
) -> tuple[str, list]:
    reply, updated_history, _trace = await run_agent_with_trace(message, history, session)
    return reply, updated_history
