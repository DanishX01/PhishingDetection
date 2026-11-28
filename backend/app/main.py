"""FastAPI Application Entry Point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import get_settings
from backend.app.database.db import init_db
from backend.app.routes.api import router as api_router

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    description=(
        "AI-Based Phishing Website Detection Using Machine Learning and Threat Intelligence. "
        "Provides URL classification, QR code URL extraction, explainable AI feature analysis, "
        "and SQLite scan history."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/", tags=["Root"])
def root() -> dict[str, str]:
    return {
        "message": "AI-Based Phishing Website Detection API is running.",
        "docs_url": "/docs",
        "health_url": "/api/health",
    }
