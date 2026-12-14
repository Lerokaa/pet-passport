
from sqlalchemy import text

from app.database import Base, engine
from app.models import Pet, VaccinationRecord


def test_database_connection():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))

    assert result.scalar() == 1


def test_models_are_registered():
    assert "pets" in Base.metadata.tables
    assert "vaccination_records" in Base.metadata.tables


def test_vaccination_has_pet_foreign_key():
    table = VaccinationRecord.__table__
    foreign_keys = list(table.foreign_keys)

    assert len(foreign_keys) == 1
    assert foreign_keys[0].target_fullname == "pets.id"
