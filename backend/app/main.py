"""
FastAPI application entrypoint.

The ML model is loaded ONCE here, at startup (via the lifespan handler),
and reused for every request — never retrained/reloaded per-request
(see project requirement #23, Performance).
"""
from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.routes import router as api_router
from app.core.config import get_settings
from app.core.logging_config import configure_logging
from app.database.session import init_db
from app.ml.inference import load_engine

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Rejects request bodies larger than the configured limit (security: DoS prevention)."""

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > settings.MAX_REQUEST_BODY_BYTES:
            return JSONResponse(
                status_code=413,
                content={"detail": "Request body too large."},
            )
        return await call_next(request)


class TimingLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info("%s %s -> %d (%.1fms)", request.method, request.url.path,
                    response.status_code, elapsed_ms)
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up %s (%s)...", settings.APP_NAME, settings.ENVIRONMENT)
    init_db()
    logger.info("Database tables ensured.")
    try:
        load_engine()
    except FileNotFoundError as e:
        # Fail loudly but don't crash the whole process — health check will
        # report model_loaded=False so operators/orchestrators can detect it.
        logger.error("ML model artifacts could not be loaded: %s", e)
    yield
    logger.info("Shutting down %s...", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Real-time fake job posting detection API. Analyzes job postings using "
        "an NLP + machine learning pipeline trained on the EMSCAD dataset, "
        "returning a fraud probability, a 0-100 risk score, and human-readable "
        "explanations."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)
app.add_middleware(RequestSizeLimitMiddleware)
app.add_middleware(TimingLoggingMiddleware)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # Never leak stack traces / internals to the client (security requirement).
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "An internal error occurred."})


app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/", tags=["system"])
def root():
    return {
        "name": settings.APP_NAME,
        "status": "running",
        "docs": "/docs",
        "health": f"{settings.API_V1_PREFIX}/health",
    }
