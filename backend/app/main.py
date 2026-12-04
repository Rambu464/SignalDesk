from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import entities, health, media_registry, runs
from app.config import settings

app = FastAPI(
    title="Closure Narrative Intelligence API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(media_registry.router)
app.include_router(entities.router)
app.include_router(runs.router)
