from datetime import date, time

from pydantic import BaseModel, ConfigDict


class SlotCreate(BaseModel):
    slot_date: date
    slot_time: time


class SlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slot_date: date
    slot_time: time
    is_available: bool
