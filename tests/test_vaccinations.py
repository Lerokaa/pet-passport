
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

def test_get_pet_vaccinations(client, test_engine):
    today = date.today()

    records = [
        VaccinationRecord(
            pet_id=1,
            veterinarian_name="Иванов И.И.",
            vaccine_name="Мультикан-8",
            vaccination_date=today - timedelta(days=10),
            batch_number="ABC123",
            expiry_date=today + timedelta(days=365),
        ),
        VaccinationRecord(
            pet_id=1,
            veterinarian_name="Петров П.П.",
            vaccine_name="Рабизин",
            vaccination_date=today - timedelta(days=5),
            batch_number="DEF456",
            expiry_date=today + timedelta(days=180),
        ),
    ]

    with Session(test_engine) as session:
        session.add_all(records)
        session.commit()

    response = client.get("/pets/1/vaccinations")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2
    assert {record["vaccine_name"] for record in data} == {
        "Мультикан-8",
        "Рабизин",
    }
    assert all(record["pet_id"] == 1 for record in data)

def test_get_vaccinations_for_pet_without_records(client):
    response = client.get("/pets/1/vaccinations")

    assert response.status_code == 200
    assert response.json() == []


def test_get_vaccinations_for_missing_pet(client):
    response = client.get("/pets/999/vaccinations")

    assert response.status_code == 404


def test_get_vaccinations_returns_only_records_of_requested_pet(
    client,
    test_engine,
):
    today = date.today()

    with Session(test_engine) as session:
        second_pet = Pet(name="Мурка", species="Кошка")
        session.add(second_pet)
        session.commit()

        session.add_all([
            VaccinationRecord(
                pet_id=1,
                veterinarian_name="Иванов И.И.",
                vaccine_name="Мультикан-8",
                vaccination_date=today - timedelta(days=10),
                batch_number="ABC123",
                expiry_date=today + timedelta(days=365),
            ),
            VaccinationRecord(
                pet_id=second_pet.id,
                veterinarian_name="Петров П.П.",
                vaccine_name="Рабизин",
                vaccination_date=today - timedelta(days=5),
                batch_number="DEF456",
                expiry_date=today + timedelta(days=180),
            ),
        ])
        second_pet_id = second_pet.id
        session.commit()

    response = client.get(f"/pets/{second_pet_id}/vaccinations")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["pet_id"] == second_pet_id
    assert data[0]["vaccine_name"] == "Рабизин"


def test_get_vaccinations_does_not_change_database(client, test_engine):
    today = date.today()

    with Session(test_engine) as session:
        session.add(
            VaccinationRecord(
                pet_id=1,
                veterinarian_name="Иванов И.И.",
                vaccine_name="Мультикан-8",
                vaccination_date=today - timedelta(days=10),
                batch_number="ABC123",
                expiry_date=today + timedelta(days=365),
            )
        )
        session.commit()

    with Session(test_engine) as session:
        records_before = session.scalars(
            select(VaccinationRecord)
        ).all()

        data_before = [
            (
                record.id,
                record.pet_id,
                record.veterinarian_name,
                record.vaccine_name,
                record.vaccination_date,
                record.batch_number,
                record.expiry_date,
            )
            for record in records_before
        ]

    response = client.get("/pets/1/vaccinations")

    assert response.status_code == 200

    with Session(test_engine) as session:
        records_after = session.scalars(
            select(VaccinationRecord)
        ).all()

        data_after = [
            (
                record.id,
                record.pet_id,
                record.veterinarian_name,
                record.vaccine_name,
                record.vaccination_date,
                record.batch_number,
                record.expiry_date,
            )
            for record in records_after
        ]

    assert data_after == data_before

def test_get_pet(client):
    response = client.get("/pets/1")

    assert response.status_code == 200
    assert response.json() == {
        "id": 1,
        "name": "Барсик",
        "species": "Кошка",
    }


def test_get_missing_pet(client):
    response = client.get("/pets/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Pet not found"


def test_get_pet_with_invalid_id(client):
    response = client.get("/pets/invalid")

    assert response.status_code == 422


def test_get_pet_does_not_change_database(client, test_engine):
    with Session(test_engine) as session:
        pet_before = session.get(Pet, 1)

        data_before = (
            pet_before.id,
            pet_before.name,
            pet_before.species,
        )

    response = client.get("/pets/1")

    assert response.status_code == 200

    with Session(test_engine) as session:
        pet_after = session.get(Pet, 1)

        data_after = (
            pet_after.id,
            pet_after.name,
            pet_after.species,
        )

    assert data_after == data_before


def test_get_pet_returns_correct_data_for_requested_pet(
    client,
    test_engine,
):
    with Session(test_engine) as session:
        second_pet = Pet(name="Мурка", species="Кошка")
        session.add(second_pet)
        session.commit()
        second_pet_id = second_pet.id

    response = client.get(f"/pets/{second_pet_id}")

    assert response.status_code == 200
    assert response.json() == {
        "id": second_pet_id,
        "name": "Мурка",
        "species": "Кошка",
    }