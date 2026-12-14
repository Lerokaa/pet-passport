
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Pet, VaccinationRecord
from app.schemas import VaccinationCreate, VaccinationResponse

router = APIRouter(prefix="/vaccinations", tags=["Vaccinations"])


def get_session():
    with Session(engine) as session:
        yield session


@router.post("/", response_model=VaccinationResponse, status_code=201)
def create_vaccination(
    data: VaccinationCreate,
    session: Session = Depends(get_session),
):
    pet = session.get(Pet, data.pet_id)

    if pet is None:
        raise HTTPException(
            status_code=404,
            detail="Pet not found",
        )

    if data.vaccination_date > date.today():
        raise HTTPException(
            status_code=422,
            detail="Vaccination date cannot be in the future",
        )

    if data.vaccination_date > data.expiry_date:
        raise HTTPException(
            status_code=422,
            detail="Vaccination date cannot be after expiry date",
        )

    vaccination = VaccinationRecord(
        pet_id=data.pet_id,
        veterinarian_name=data.veterinarian_name,
        vaccine_name=data.vaccine_name,
        vaccination_date=data.vaccination_date,
        batch_number=data.batch_number,
        expiry_date=data.expiry_date,
    )

    session.add(vaccination)
    session.commit()
    session.refresh(vaccination)

    return vaccination
