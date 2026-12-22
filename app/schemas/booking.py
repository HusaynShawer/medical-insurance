from datetime import date
from typing import Optional

from pydantic import BaseModel

from app.schemas.doctor import DoctorItem


class SearchRequest(BaseModel):
    national_id: str
    symptom: str


class SearchResponse(BaseModel):
    customer_name: str
    city: str
    specialization: str
    doctors: list[DoctorItem]


class ConfirmRequest(BaseModel):
    national_id: str
    doctor_id: int
    slot_id: int


class ConfirmResponse(BaseModel):
    appointment_id: int
    slot_id: Optional[int] = None
    customer_name: str
    doctor_name: str
    specialization: str
    city: str
    appointment_date: date
    appointment_time: str
    status: str
