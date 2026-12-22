from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Appointment, DoctorSlot

VALID_TRANSITIONS = {
    "pending": ["confirmed", "cancelled"],
    "confirmed": ["completed", "cancelled"],
    "completed": [],
    "cancelled": [],
}


async def release_slot(appointment: Appointment, session: AsyncSession) -> None:
    slot = None
    if appointment.slot_id:
        slot = await session.get(DoctorSlot, appointment.slot_id)
    if not slot:
        result = await session.execute(
            select(DoctorSlot).where(
                DoctorSlot.doctor_id == appointment.doctor_id,
                DoctorSlot.slot_date == appointment.appointment_date,
            )
        )
        slot = result.scalars().first()
    if slot:
        slot.is_available = True


async def update_appointment_status(
    appointment_id: int,
    new_status: str,
    session: AsyncSession,
) -> Appointment:
    result = await session.execute(
        select(Appointment).where(Appointment.id == appointment_id)
    )
    appointment = result.scalar_one_or_none()
    if not appointment:
        raise ValueError(f"❌ الحجز رقم {appointment_id} غير موجود")

    allowed = VALID_TRANSITIONS.get(appointment.status, [])
    if new_status not in allowed:
        raise ValueError(
            f"❌ لا يمكن تغيير الحالة من '{appointment.status}' إلى '{new_status}'. "
            f"الحالات المسموحة: {allowed or ['لا يوجد — حالة نهائية']}"
        )

    if new_status == "cancelled":
        await release_slot(appointment, session)

    appointment.status = new_status
    await session.commit()
    await session.refresh(appointment)
    return appointment


async def get_appointment(
    appointment_id: int,
    session: AsyncSession,
) -> Appointment:
    result = await session.execute(
        select(Appointment).where(Appointment.id == appointment_id)
    )
    appointment = result.scalar_one_or_none()
    if not appointment:
        raise ValueError(f"❌ الحجز رقم {appointment_id} غير موجود")
    return appointment


async def get_all_appointments(session: AsyncSession) -> list[Appointment]:
    result = await session.execute(select(Appointment))
    return list(result.scalars().all())
