from datetime import date
from typing import Optional

from pydantic import BaseModel


class StatusUpdate(BaseModel):
    status: str


class AppointmentOut(BaseModel):
    id: int
    customer_id: int
    customer_name: Optional[str] = None
    doctor_id: int
    doctor_name: Optional[str] = None
    slot_id: Optional[int] = None
    appointment_date: date
    appointment_time: Optional[str] = None
    status: str
