
from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Pet(Base):
    __tablename__ = "pets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    species: Mapped[str] = mapped_column(String, nullable=False)

    vaccination_records: Mapped[list["VaccinationRecord"]] = relationship(
        back_populates="pet"
    )


class VaccinationRecord(Base):
    __tablename__ = "vaccination_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pet_id: Mapped[int] = mapped_column(ForeignKey("pets.id"), nullable=False)
    veterinarian_name: Mapped[str] = mapped_column(String, nullable=False)
    vaccine_name: Mapped[str] = mapped_column(String, nullable=False)
    vaccination_date: Mapped[Date] = mapped_column(Date, nullable=False)
    batch_number: Mapped[str] = mapped_column(String, nullable=False)
    expiry_date: Mapped[Date] = mapped_column(Date, nullable=False)

    pet: Mapped["Pet"] = relationship(back_populates="vaccination_records")
