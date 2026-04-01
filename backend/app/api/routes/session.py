from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_predictor_service
from app.api.schemas.telemetry import DriverTelemetryResponse, SessionTelemetryResponse
from app.application.services.predictor_service import PredictorService

router = APIRouter(prefix="/session", tags=["Session"])


@router.post("/preload")
def preload_prediction_assets(
    season: int = Query(default=2026, ge=2018),
    service: PredictorService = Depends(get_predictor_service),
) -> dict[str, str | int]:
    service.preload(season=season)
    return {
        "status": "ok",
        "season": season,
        "message": "Preload complete. Model/data caches are warm.",
    }


@router.get("/telemetry", response_model=SessionTelemetryResponse)
def session_telemetry(
    season: int = Query(default=2026, ge=2018),
    round_number: int = Query(..., ge=1, le=30),
    service: PredictorService = Depends(get_predictor_service),
) -> SessionTelemetryResponse:
    telemetry = service.session_telemetry(season=season, round_number=round_number)
    return SessionTelemetryResponse(
        season=telemetry.season,
        round_number=telemetry.round_number,
        event_name=telemetry.event_name,
        weather={k: round(v, 3) for k, v in telemetry.weather.items()},
        drivers=[
            DriverTelemetryResponse(
                driver_code=driver.driver_code,
                average_speed_kph=round(driver.average_speed_kph, 3),
                avg_lap_time_seconds=round(driver.avg_lap_time_seconds, 3),
                dominant_compound=driver.dominant_compound,
                stint_count=driver.stint_count,
            )
            for driver in telemetry.drivers
        ],
    )
