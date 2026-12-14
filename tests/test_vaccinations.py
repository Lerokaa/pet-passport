
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.main import app
from app.models import Pet
from app.routers.vaccinations import get_session


@pytest.fixture
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=test_engine)

    with Session(test_engine) as session:
        pet = Pet(name="Барсик", species="Кошка")
        session.add(pet)
        session.commit()

    def override_get_session():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    test_engine.dispose()


def valid_data():
    return {
        "pet_id": 1,
        "veterinarian_name": "Иванов И.И.",
        "vaccine_name": "Мультикан-8",
        "vaccination_date": "2026-12-10",
        "batch_number": "ABC123",
        "expiry_date": "2027-12-10",
    }


def test_create_vaccination(client):
    response = client.post("/vaccinations/", json=valid_data())

    assert response.status_code == 201
    assert response.json()["pet_id"] == 1
    assert response.json()["vaccine_name"] == "Мультикан-8"


def test_create_vaccination_for_missing_pet(client):
    data = valid_data()
    data["pet_id"] = 999

    response = client.post("/vaccinations/", json=data)

    assert response.status_code == 404


def test_future_vaccination_date_is_rejected(client):
    data = valid_data()
    data["vaccination_date"] = (
        date.today() + timedelta(days=1)
    ).isoformat()

    response = client.post("/vaccinations/", json=data)

    assert response.status_code == 422


def test_vaccination_after_expiry_is_rejected(client):
    data = valid_data()
    data["vaccination_date"] = "2027-12-11"
    data["expiry_date"] = "2027-12-10"

    response = client.post("/vaccinations/", json=data)

    assert response.status_code == 422


def test_missing_required_field_is_rejected(client):
    data = valid_data()
    del data["vaccine_name"]

    response = client.post("/vaccinations/", json=data)

    assert response.status_code == 422
