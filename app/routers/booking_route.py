from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.schemas.booking import (
    ConfirmRequest,
    ConfirmResponse,
    SearchRequest,
    SearchResponse,
)
from app.services.booking_service import confirm_booking, search_doctors

router = APIRouter(prefix="/booking", tags=["Booking"])


@router.post("/search", response_model=SearchResponse)
async def search(
    request: SearchRequest,
    session: AsyncSession = Depends(get_session),
):
    try:
        return await search_doctors(
            national_id=request.national_id,
            symptom=request.symptom,
            session=session,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.post("/confirm", response_model=ConfirmResponse)
async def confirm(
    request: ConfirmRequest,
    session: AsyncSession = Depends(get_session),
):
    try:
        return await confirm_booking(
            national_id=request.national_id,
            doctor_id=request.doctor_id,
            slot_id=request.slot_id,
            session=session,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
