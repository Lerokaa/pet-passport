from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Pet, VaccinationRecord
from app.routers.vaccinations import get_session
from app.schemas import PetResponse, VaccinationResponse

router = APIRouter(prefix="/pets", tags=["Pets"])

@router.get("/{pet_id}", response_model=PetResponse)
def get_pet(
    pet_id: int,
    session: Session = Depends(get_session),
):
    pet = session.get(Pet, pet_id)

    if pet is None:
        raise HTTPException(
            status_code=404,
            detail="Pet not found",
        )

    return pet

@router.get("/{pet_id}/vaccinations", response_model=list[VaccinationResponse])
def get_pet_vaccinations(
    pet_id: int,
    session: Session = Depends(get_session),
):
    pet = session.get(Pet, pet_id)

    if pet is None:
        raise HTTPException(
            status_code=404,
            detail="Pet not found",
        )

    statement = select(VaccinationRecord).where(
        VaccinationRecord.pet_id == pet_id
    )

    vaccinations = session.scalars(statement).all()

    return vaccinations