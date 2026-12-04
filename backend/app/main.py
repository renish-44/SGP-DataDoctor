"""DataDoctor AI — FastAPI Application Entrypoint."""
from __future__ import annotations

# Preload scikit-learn before Polars/Matplotlib on Windows to avoid vcomp140.dll
# initialization failures (WinError 1114) when OpenMP/Polars DLLs load first.
try:
    import sklearn as _sklearn  # noqa: F401
except Exception:
    pass

import sys
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

# Ensure project root (containing `datadoctor/`) is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from .config import get_settings
from .database import close_mongo_connection, connect_to_mongo
from .routers import (
    admin,
    ai,
    analysis,
    audit,
    auth,
    cleaning,
    dashboard,
    datasets,
    diagnostics,
    drift,
    reports,
    timeseries,
    visualization,
)
from .utils.limiter import limiter

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongo()
    yield
    await close_mongo_connection()


app = FastAPI(
    title=settings.APP_NAME,
    description=f"{settings.APP_TAGLINE} — Automated EDA, Data Quality Inspection, Cleaning, Drift Detection & AI Insights",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def safe_unhandled_exception(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred while processing your request."},
    )


app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(datasets.router)
app.include_router(analysis.router)
app.include_router(cleaning.router)
app.include_router(visualization.router)
app.include_router(ai.router)
app.include_router(drift.router)
app.include_router(timeseries.router)
app.include_router(diagnostics.router)
app.include_router(reports.router)
app.include_router(dashboard.router)
app.include_router(audit.router)


@app.get("/api/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "tagline": settings.APP_TAGLINE,
        "version": settings.APP_VERSION,
    }
