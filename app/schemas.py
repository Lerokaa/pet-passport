
from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class VaccinationCreate(BaseModel):
    pet_id: int
    veterinarian_name: str = Field(min_length=1)
    vaccine_name: str = Field(min_length=1)
    vaccination_date: date
    batch_number: str = Field(min_length=1)
    expiry_date: date


class VaccinationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pet_id: int
    veterinarian_name: str
    vaccine_name: str
    vaccination_date: date
    batch_number: str
    expiry_date: date

class PetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    species: str