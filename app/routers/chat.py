import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.agent import (
    AgentConfigurationError,
    AgentExecutionError,
    get_provider_name,
    run_agent,
)
from app.config import get_settings
from app.database import get_session
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["Chat Agent"])

sessions: dict = {}


@router.post("/", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    session: AsyncSession = Depends(get_session),
):
    settings = get_settings()
    session_id = body.session_id or str(uuid.uuid4())
    history = sessions.get(session_id, [])

    try:
        provider = get_provider_name()
        reply, updated_history = await run_agent(
            message=body.message,
            history=history,
            session=session,
        )
    except AgentConfigurationError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except AgentExecutionError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e

    sessions[session_id] = updated_history[-settings.max_history_turns :]
    while len(sessions) > settings.max_chat_sessions:
        sessions.pop(next(iter(sessions)))

    return {
        "reply": reply,
        "session_id": session_id,
        "provider": provider,
    }


@router.delete("/{session_id}")
async def clear_session(session_id: str):
    sessions.pop(session_id, None)
    return {"message": "تم مسح المحادثة"}
