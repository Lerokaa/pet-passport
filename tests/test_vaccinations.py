
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.main import app
from app.models import Pet, VaccinationRecord
from app.routers.vaccinations import get_session


@pytest.fixture
def test_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    with Session(engine) as session:
        pet = Pet(name="Барсик", species="Кошка")
        session.add(pet)
        session.commit()

    yield engine

    engine.dispose()


@pytest.fixture
def client(test_engine):
    def override_get_session():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    # Не запускаем lifespan приложения:
    # таблицы тестовой базы уже созданы в фикстуре test_engine.
    # Это также позволяет не создавать рабочую БД во время тестов.
    test_client = TestClient(app)

    yield test_client

    app.dependency_overrides.pop(get_session, None)


def valid_data():
    today = date.today()

    return {
        "pet_id": 1,
        "veterinarian_name": "Иванов И.И.",
        "vaccine_name": "Мультикан-8",
        "vaccination_date": str(today - timedelta(days=1)),
        "batch_number": "ABC123",
        "expiry_date": str(today + timedelta(days=365)),
    }


def get_vaccination_count(test_engine):
    with Session(test_engine) as session:
        return session.scalar(
            select(func.count()).select_from(VaccinationRecord)
        )


def test_create_vaccination(client, test_engine):
    data = valid_data()

    response = client.post("/vaccinations/", json=data)

    assert response.status_code == 201
    assert response.json()["pet_id"] == 1
    assert response.json()["vaccine_name"] == "Мультикан-8"

    # Проверяем, что запись действительно сохранилась в БД.
    with Session(test_engine) as session:
        saved_record = session.get(
            VaccinationRecord,
            response.json()["id"],
        )

        assert saved_record is not None
        assert saved_record.pet_id == data["pet_id"]
        assert saved_record.vaccine_name == data["vaccine_name"]
        assert saved_record.batch_number == data["batch_number"]

    assert get_vaccination_count(test_engine) == 1


def test_create_vaccination_for_missing_pet(client, test_engine):
    data = valid_data()
    data["pet_id"] = 999

    response = client.post("/vaccinations/", json=data)

    assert response.status_code == 404
    assert get_vaccination_count(test_engine) == 0


def test_future_vaccination_date_is_rejected(client, test_engine):
    data = valid_data()
    data["vaccination_date"] = (
        date.today() + timedelta(days=1)
    ).isoformat()

    response = client.post("/vaccinations/", json=data)

    assert response.status_code == 422
    assert get_vaccination_count(test_engine) == 0


def test_vaccination_after_expiry_is_rejected(client, test_engine):
    today = date.today()
    data = valid_data()
    data["vaccination_date"] = str(today - timedelta(days=1))
    data["expiry_date"] = str(today - timedelta(days=2))

    response = client.post("/vaccinations/", json=data)

    assert response.status_code == 422
    assert get_vaccination_count(test_engine) == 0


def test_missing_required_field_is_rejected(client, test_engine):
    data = valid_data()
    del data["vaccine_name"]

    response = client.post("/vaccinations/", json=data)

    assert response.status_code == 422
    assert get_vaccination_count(test_engine) == 0
