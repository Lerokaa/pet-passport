
from fastapi import FastAPI

from app.database import create_tables
from app.routers.vaccinations import router as vaccinations_router

app = FastAPI(
    title="Pet Passport API",
    description="API электронного паспорта домашнего животного",
    version="1.0.0",
)


@app.on_event("startup")
def startup():
    create_tables()


app.include_router(vaccinations_router)
