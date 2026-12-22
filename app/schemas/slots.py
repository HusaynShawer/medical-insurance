from datetime import date, time

from pydantic import BaseModel, ConfigDict


class SlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slot_date: date
    slot_time: time
    is_available: bool = True


class DoctorSlotsResponse(BaseModel):
    doctor_id: int
    doctor_name: str
    specialization: str
    available_slots: list[SlotOut]
