from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Doctor, DoctorSlot
from app.services.booking_service import (
    confirm_booking as _confirm_booking,
    search_doctors as _search_doctors,
)


async def search_doctors(
    national_id: str,
    symptom: str,
    session: AsyncSession,
) -> dict:
    try:
        result = await _search_doctors(
            national_id=national_id,
            symptom=symptom,
            session=session,
        )
    except ValueError as e:
        return {"error": str(e)}
    return {**result, "symptom": symptom}


async def get_slots(
    doctor_id: int,
    session: AsyncSession,
) -> dict:
    result = await session.execute(select(Doctor).where(Doctor.id == doctor_id))
    doctor = result.scalar_one_or_none()
    if not doctor:
        return {"error": "الدكتور غير موجود"}

    today = date.today()
    result = await session.execute(
        select(DoctorSlot)
        .where(
            DoctorSlot.doctor_id == doctor_id,
            DoctorSlot.slot_date >= today,
            DoctorSlot.is_available.is_(True),
        )
        .order_by(DoctorSlot.slot_date, DoctorSlot.slot_time)
    )
    slots = result.scalars().all()
    if not slots:
        return {
            "error": f"لا توجد مواعيد متاحة للدكتور {doctor.name}",
            "doctor_name": doctor.name,
        }

    return {
        "doctor_id": doctor.id,
        "doctor_name": doctor.name,
        "specialization": doctor.specialization,
        "city": doctor.city,
        "slots": [
            {
                "id": s.id,
                "date": str(s.slot_date),
                "time": str(s.slot_time),
            }
            for s in slots
        ],
    }


async def confirm_booking(
    national_id: str,
    doctor_id: int,
    slot_id: int,
    session: AsyncSession,
) -> dict:
    try:
        result = await _confirm_booking(
            national_id=national_id,
            doctor_id=doctor_id,
            slot_id=slot_id,
            session=session,
        )
    except ValueError as e:
        return {"error": str(e)}
    return {"success": True, **result}


TOOL_EXECUTORS = {
    "search_doctors": search_doctors,
    "get_slots": get_slots,
    "confirm_booking": confirm_booking,
}
