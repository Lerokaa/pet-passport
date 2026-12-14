
# python -m scripts.seed - для запуска проверки есть ли уже запись в таблице Pet и добавления тестового питомца, если его нет

from sqlalchemy.orm import Session

from app.database import Base, engine
from app.models import Pet


def seed_database():
    Base.metadata.create_all(bind=engine)

    with Session(engine) as session:
        existing_pet = session.get(Pet, 1)

        if existing_pet is None:
            test_pet = Pet(
                name="Барсик",
                species="Кошка",
            )
            session.add(test_pet)
            session.commit()
            print("Тестовый питомец добавлен.")
        else:
            print("Тестовый питомец уже существует.")


if __name__ == "__main__":
    seed_database()
