"""Qualineer API application."""
from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from .config import settings
from .db import SessionLocal, engine, init_db
from .engine.registry import all_records
from .models import Tool
from .routes import cases, tools
from .security import GuardMiddleware

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


def seed_tools() -> int:
    """Upserts all 54 tools so the table always matches the code."""
    with SessionLocal() as db:
        existing = {t.slug: t for t in db.scalars(select(Tool)).all()}
        for rec in all_records():
            row = existing.get(rec["slug"]) or Tool(slug=rec["slug"], number=rec["number"])
            for field in ("number", "category", "name", "description", "when_to_use", "data_requirements", "guidance", "keywords",
                          "inputs_schema", "outputs_schema", "accepted_formats", "status", "engine_kind", "executor"):
                setattr(row, field, rec[field])
            db.add(row)
        db.commit()
        return db.query(Tool).count()


_ready = False


def ensure_ready() -> None:
    """Creates tables and seeds tools once per process (serverless runtimes may skip the lifespan hook)."""
    global _ready
    if _ready:
        return
    for attempt in range(3):
        try:
            init_db()
            seed_tools()
            _ready = True
            return
        except SQLAlchemyError as exc:  # another instance may be creating/seeding at the same moment
            logging.getLogger("qualineer").warning("start-up init attempt %s failed: %s", attempt + 1, exc.__class__.__name__)
            time.sleep(0.5 * (attempt + 1))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_ready()
    yield


app = FastAPI(title="Qualineer API", version=settings.version, lifespan=lifespan, docs_url="/api/docs", openapi_url="/api/openapi.json")
app.add_middleware(GuardMiddleware)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["GET", "POST", "PATCH", "DELETE"],
                   allow_headers=["Content-Type", "X-Device-Token"], expose_headers=["Content-Disposition", "X-Content-SHA256", "X-Filename"])


@app.exception_handler(RequestValidationError)
async def validation_handler(_request, exc: RequestValidationError):
    return JSONResponse({"detail": {"code": "invalid_request", "fields": [".".join(str(p) for p in e["loc"][1:]) for e in exc.errors()]}}, status_code=422)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "product": settings.app_name, "version": settings.version, "ai_enabled": settings.ai_enabled, "ai_provider": settings.ai_provider if settings.ai_enabled else None,
            "ai_model": settings.ai_model if settings.ai_enabled else None,
            "database": engine.dialect.name, "ready": _ready,
            "limits": {"max_upload_bytes": settings.max_upload_bytes, "max_rows": settings.max_rows, "formats": sorted(settings.allowed_upload_ext)}}


app.include_router(tools.router)
app.include_router(cases.router)

ensure_ready()
