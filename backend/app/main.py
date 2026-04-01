from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes.predict import router as predict_router
from app.api.routes.session import router as session_router
from app.core.config import get_settings
from app.core.exceptions import DataIngestionError, ModelNotTrainedError, PredictionError
from app.startup import preload_model, validate_artifacts

settings = get_settings()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    missing = validate_artifacts(settings=settings, strict=settings.require_startup_artifacts)
    if missing:
        logger.warning("Startup artifacts missing: %s", ", ".join(str(path) for path in missing))
    if settings.enable_startup_preload:
        preload_model(season=settings.preload_season)
        logger.info("Startup preload completed for season %s", settings.preload_season)
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Formula 1 race prediction API using FastF1, Ergast, XGBoost, and Monte Carlo simulation.",
    lifespan=lifespan,
)

# Allow browser-based Flutter/web apps to call the API (preflight OPTIONS support).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(DataIngestionError)
async def ingestion_error_handler(_: Request, exc: DataIngestionError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(ModelNotTrainedError)
async def model_not_ready_handler(_: Request, exc: ModelNotTrainedError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(PredictionError)
async def prediction_error_handler(_: Request, exc: PredictionError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


app.include_router(predict_router)
app.include_router(session_router)
