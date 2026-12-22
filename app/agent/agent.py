from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.gemini_agent import (
    AgentConfigurationError,
    AgentExecutionError,
    run_agent as run_gemini,
    run_agent_with_trace as run_gemini_with_trace,
)
from app.config import get_settings


def get_provider_name() -> str:
    provider = (get_settings().chat_provider or "gemini").lower()
    if provider != "gemini":
        raise AgentConfigurationError(
            f"Unsupported chat provider '{provider}'. This project is configured for 'gemini'."
        )
    return provider


async def run_agent(
    message: str,
    history: list,
    session: AsyncSession,
) -> tuple[str, list]:
    get_provider_name()
    return await run_gemini(message, history, session)


async def run_agent_with_trace(
    message: str,
    history: list,
    session: AsyncSession,
) -> tuple[str, list, list]:
    get_provider_name()
    return await run_gemini_with_trace(message, history, session)


__all__ = [
    "AgentConfigurationError",
    "AgentExecutionError",
    "get_provider_name",
    "run_agent",
    "run_agent_with_trace",
]
