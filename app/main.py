"""FastAPI application factory and route registration.

This module wires together: the API routers (recommendations, institutes,
branches, search), the Jinja2-rendered frontend pages (home, form,
results), static file serving, CORS, startup dataset loading, and
global exception handling so every error - dataset issues, validation
errors, or anything unexpected - comes back as a consistent JSON envelope
on the API and a friendly message on the HTML pages.
"""
from __future__ import annotations

import logging

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api import branches, institutes, recommendations, search
from app.config import BASE_DIR, settings
from app.services.data_loader import get_dataset
from app.utils.exceptions import DatasetError
from app.utils.logging_config import configure_logging
from app.utils.state_mapper import ALL_STATES

configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Fail fast and loud if the dataset can't be loaded, rather than
    letting the first user request discover a broken deployment.
    """
    try:
        dataset = get_dataset()
        logger.info("Startup dataset load OK: %d rows.", len(dataset))
    except DatasetError as exc:
        logger.error("Startup dataset load FAILED: %s", exc)
        # Intentionally not re-raised: the server still starts so that the
        # HTML pages can render a clear "dataset missing" message instead of
        # the process refusing to boot entirely.
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="A rule-based JEE college and branch recommendation engine "
                "covering IITs, NITs, IIITs, and GFTIs.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app.include_router(recommendations.router)
app.include_router(institutes.router)
app.include_router(branches.router)
app.include_router(search.router)


@app.exception_handler(DatasetError)
def _dataset_error_handler(request: Request, exc: DatasetError) -> JSONResponse:
    logger.error("DatasetError on %s: %s", request.url.path, exc)
    return JSONResponse(status_code=503, content={"error": "dataset_error", "detail": str(exc)})


@app.exception_handler(RequestValidationError)
def _validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    logger.warning("Validation error on %s: %s", request.url.path, exc.errors())
    return JSONResponse(
        status_code=422,
        content={"error": "validation_error", "detail": jsonable_encoder(exc.errors())},
    )


@app.exception_handler(Exception)
def _unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"error": "internal_error", "detail": "An unexpected error occurred."},
    )


# ---------------------------------------------------------------------------
# Frontend pages
# ---------------------------------------------------------------------------

@app.get("/", include_in_schema=False)
def home_page(request: Request):
    return templates.TemplateResponse(request, "home.html", {"app_name": settings.app_name})


@app.get("/recommend", include_in_schema=False)
def recommend_page(request: Request):
    return templates.TemplateResponse(
        request,
        "form.html",
        {
            "app_name": settings.app_name,
            "states": ALL_STATES,
            "career_goals": [
                "Software Engineer", "AI/ML", "Research", "Higher Studies",
                "MBA", "Government Jobs", "Startup Founder", "Undecided",
            ],
            "interests": [
                "Love coding", "Prefer mathematics", "Interested in electronics",
                "Interested in mechanical systems", "Like research",
                "Prefer management", "Entrepreneurial mindset",
            ],
        },
    )


@app.get("/results", include_in_schema=False)
def results_page(request: Request):
    return templates.TemplateResponse(request, "results.html", {"app_name": settings.app_name})


@app.get("/health", tags=["meta"])
def health_check() -> dict:
    """Basic liveness/readiness probe for deployment platforms."""
    try:
        dataset = get_dataset()
        return {"status": "ok", "rows_loaded": len(dataset)}
    except DatasetError as exc:
        return {"status": "degraded", "detail": str(exc)}
