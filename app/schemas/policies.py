from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, model_validator


class PolicyCreate(BaseModel):
    national_id: str
    package_id: int
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def validate_dates(self) -> "PolicyCreate":
        if self.end_date <= self.start_date:
            raise ValueError("تاريخ الانتهاء يجب أن يكون بعد تاريخ البداية")
        return self


class PolicyUpdate(BaseModel):
    package_id: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class PolicyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    package_id: int
    start_date: date
    end_date: date
    is_active: bool
