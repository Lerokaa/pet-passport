from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import create_tables
from app.routers.pets import router as pets_router
from app.routers.vaccinations import router as vaccinations_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(
    title="Pet Passport API",
    description="API электронного паспорта домашнего животного",
    version="1.0.0",
    lifespan=lifespan,
)


app.include_router(vaccinations_router)
app.include_router(pets_router)