"""FastAPI entrypoint for the Gravity Investment Intelligence Platform."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import settings
from app.database import SessionLocal, init_db
from app.services.seed_service import seed_if_empty


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_if_empty(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Advisory-only AI-Powered Sector & Stock Investment Intelligence Platform for India (NSE/BSE). "
        "Zero broker integration and zero trade execution."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def advisory_boundary_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Advisory-Only"] = "true"
    response.headers["X-Broker-Execution"] = "disabled"
    return response


app.include_router(router)
