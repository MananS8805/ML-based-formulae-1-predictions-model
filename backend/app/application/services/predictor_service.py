from __future__ import annotations

import time
from typing import Any

from app.application.use_cases.predict_race import RacePredictionUseCase
from app.application.use_cases.session_telemetry import SessionTelemetryUseCase
from app.core.config import Settings
from app.domain.entities.prediction import PodiumPrediction, ScenarioPrediction, WinnerPrediction
from app.domain.entities.telemetry import SessionTelemetrySummary
from app.infrastructure.cache.cache_manager import PersistentTTLCache


class PredictorService:
    def __init__(
        self,
        prediction_use_case: RacePredictionUseCase,
        telemetry_use_case: SessionTelemetryUseCase,
        cache: PersistentTTLCache[Any],
        settings: Settings,
    ) -> None:
        self.prediction_use_case = prediction_use_case
        self.telemetry_use_case = telemetry_use_case
        self.cache = cache
        self.settings = settings

    def _predict_cached(
        self,
        season: int,
        round_number: int | None,
        iterations: int | None,
    ) -> tuple[WinnerPrediction, PodiumPrediction]:
        resolved_iterations = iterations or self.settings.monte_carlo_iterations
        key = (
            f"response:predict:{season}:"
            f"{round_number if round_number is not None else 'auto'}:"
            f"{resolved_iterations}"
        )
        return self.cache.get_or_set(
            key=key,
            ttl_seconds=self.settings.prediction_response_ttl_seconds,
            loader=lambda: self.prediction_use_case.predict(
                season=season,
                round_number=round_number,
                iterations=iterations,
            ),
        )

    def predict_winner(
        self,
        season: int,
        round_number: int | None = None,
        iterations: int | None = None,
    ) -> WinnerPrediction:
        winner, _ = self._predict_cached(
            season=season,
            round_number=round_number,
            iterations=iterations,
        )
        return winner

    def predict_podium(
        self,
        season: int,
        round_number: int | None = None,
        iterations: int | None = None,
    ) -> PodiumPrediction:
        _, podium = self._predict_cached(
            season=season,
            round_number=round_number,
            iterations=iterations,
        )
        return podium

    def simulate_scenario(
        self,
        season: int,
        round_number: int,
        event_name: str,
        drivers: list[dict[str, Any]],
        iterations: int | None = None,
        race_laps: int | None = None,
        dnf_probability_per_car_lap: float | None = None,
        safety_car_probability_per_lap: float | None = None,
        circuit_type: str = "Race",
        weather: dict[str, float] | None = None,
    ) -> ScenarioPrediction:
        return self.prediction_use_case.simulate_custom_scenario(
            season=season,
            round_number=round_number,
            event_name=event_name,
            drivers=drivers,
            iterations=iterations,
            race_laps=race_laps,
            dnf_probability_per_car_lap=dnf_probability_per_car_lap,
            safety_car_probability_per_lap=safety_car_probability_per_lap,
            circuit_type=circuit_type,
            weather=weather,
        )

    def session_telemetry(self, season: int, round_number: int) -> SessionTelemetrySummary:
        return self.telemetry_use_case.execute(season=season, round_number=round_number)

    def preload(self, season: int | None = None) -> None:
        self.prediction_use_case.preload(season=season)
