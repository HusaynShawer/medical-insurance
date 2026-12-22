from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.agent import AgentConfigurationError, AgentExecutionError, get_provider_name
from app.config import get_settings
from app.database import get_session
from app.evaluation.metrics import (
    aggregate_agent_results,
    build_payload,
    write_reports,
)
from app.evaluation.runner import (
    DEFAULT_OUTPUT_DIR,
    run_agent_benchmark,
    run_classification_benchmark,
)

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])


@router.get("/classification")
async def classification_evaluation():
    return run_classification_benchmark()


@router.post("/agent")
async def agent_evaluation(
    write_report: bool = Query(False),
    use_judge: bool = Query(True),
    session: AsyncSession = Depends(get_session),
):
    try:
        results = await run_agent_benchmark(session, use_judge=use_judge)
    except AgentConfigurationError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except AgentExecutionError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e

    settings = get_settings()
    payload = build_payload(
        classification=run_classification_benchmark(),
        agent=aggregate_agent_results(results),
        provider=get_provider_name(),
        model=settings.gemini_model,
    )
    if write_report:
        write_reports(payload, DEFAULT_OUTPUT_DIR)
    return payload
