from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.database import close_db, create_all_tables
from app.routers import (
    admin,
    appointments,
    booking_route,
    chat,
    customer,
    doctors,
    evaluation,
    policies,
    slots,
)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_all_tables()
    yield
    await close_db()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.include_router(booking_route.router)
app.include_router(doctors.router)
app.include_router(customer.router)
app.include_router(slots.router)
app.include_router(appointments.router)
app.include_router(admin.router)
app.include_router(policies.router)
app.include_router(chat.router)
app.include_router(evaluation.router)


@app.get("/", tags=["Health"])
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "provider": settings.chat_provider,
        "gemini_configured": bool(settings.gemini_api_key),
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
