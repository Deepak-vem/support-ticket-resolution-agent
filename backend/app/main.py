"""FastAPI application entry point.

Run locally from ``backend/`` with::

    uvicorn app.main:app --host 127.0.0.1 --port 8000
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  (registers tables on Base.metadata)
from app.api.v1.routes import admin, ai, health, kb, tickets, users
from app.core.config import settings
from app.core.logging import configure_logging
from app.db import Base, engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # MVP convenience: create tables on startup. A production deployment
    # should replace this with Alembic migrations (see README roadmap).
    Base.metadata.create_all(bind=engine)
    yield


configure_logging()
app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(tickets.router, prefix="/api/v1", tags=["tickets"])
app.include_router(ai.router, prefix="/api/v1", tags=["ai"])
app.include_router(kb.router, prefix="/api/v1", tags=["kb"])
app.include_router(users.router, prefix="/api/v1", tags=["users"])
app.include_router(admin.router, prefix="/api/v1", tags=["admin"])
