from __future__ import annotations

from pydantic import BaseModel


class DriverTelemetryResponse(BaseModel):
    driver_code: str
    average_speed_kph: float
    avg_lap_time_seconds: float
    dominant_compound: str
    stint_count: int


class SessionTelemetryResponse(BaseModel):
    season: int
    round_number: int
    event_name: str
    weather: dict[str, float]
    drivers: list[DriverTelemetryResponse]
