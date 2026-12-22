from pydantic import BaseModel, ConfigDict


class DoctorItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    specialization: str
    city: str
