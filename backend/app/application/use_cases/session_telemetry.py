from __future__ import annotations

from app.domain.entities.telemetry import SessionTelemetrySummary
from app.domain.interfaces.data_provider import RaceDataProvider


class SessionTelemetryUseCase:
    def __init__(self, data_provider: RaceDataProvider) -> None:
        self.data_provider = data_provider

    def execute(self, season: int, round_number: int) -> SessionTelemetrySummary:
        return self.data_provider.get_session_telemetry(season=season, round_number=round_number)
