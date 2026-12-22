from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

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
CHAT_UI_PATH = Path(__file__).resolve().parent.parent / "chat.html"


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

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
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
        "ui": "/ui",
    }


@app.get("/ui", include_in_schema=False)
@app.get("/chat.html", include_in_schema=False)
async def chat_ui():
    return FileResponse(CHAT_UI_PATH, media_type="text/html")


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
