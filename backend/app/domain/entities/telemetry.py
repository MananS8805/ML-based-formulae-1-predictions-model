from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class DriverTelemetry:
    driver_code: str
    average_speed_kph: float
    avg_lap_time_seconds: float
    dominant_compound: str
    stint_count: int


@dataclass(slots=True)
class SessionTelemetrySummary:
    season: int
    round_number: int
    event_name: str
    weather: dict[str, float]
    drivers: list[DriverTelemetry]
