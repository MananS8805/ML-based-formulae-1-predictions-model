from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_predictor_service
from app.domain.entities.prediction import (
    DriverPrediction,
    PodiumPrediction,
    ScenarioPrediction,
    WinnerPrediction,
)
from app.domain.entities.telemetry import DriverTelemetry, SessionTelemetrySummary

os.environ.setdefault("ENABLE_STARTUP_PRELOAD", "false")
os.environ.setdefault("REQUIRE_STARTUP_ARTIFACTS", "false")

from app.main import app


class StubPredictorService:
    def preload(self, season: int | None = None) -> None:
        return

    def predict_winner(self, season: int, round_number: int | None = None, iterations: int | None = None) -> WinnerPrediction:
        resolved_round = round_number or 7
        lead = DriverPrediction(
            driver_code="VER",
            driver_name="Max Verstappen",
            team_name="Red Bull Racing",
            team_color="#3671C6",
            expected_position=1.2,
            win_probability=0.41,
            podium_probability=0.78,
        )
        alt = DriverPrediction(
            driver_code="LEC",
            driver_name="Charles Leclerc",
            team_name="Ferrari",
            team_color="#ED1131",
            expected_position=2.1,
            win_probability=0.31,
            podium_probability=0.72,
        )
        return WinnerPrediction(
            season=season,
            round_number=resolved_round,
            event_name="Australian Grand Prix",
            simulated_iterations=iterations or 12000,
            winner=lead,
            contenders=[lead, alt],
        )

    def predict_podium(self, season: int, round_number: int | None = None, iterations: int | None = None) -> PodiumPrediction:
        resolved_round = round_number or 7
        ranking = [
            DriverPrediction(
                driver_code="VER",
                driver_name="Max Verstappen",
                team_name="Red Bull Racing",
                team_color="#3671C6",
                expected_position=1.2,
                win_probability=0.41,
                podium_probability=0.78,
            ),
            DriverPrediction(
                driver_code="LEC",
                driver_name="Charles Leclerc",
                team_name="Ferrari",
                team_color="#ED1131",
                expected_position=2.1,
                win_probability=0.31,
                podium_probability=0.72,
            ),
            DriverPrediction(
                driver_code="NOR",
                driver_name="Lando Norris",
                team_name="McLaren",
                team_color="#FF8000",
                expected_position=3.0,
                win_probability=0.15,
                podium_probability=0.65,
            ),
        ]
        return PodiumPrediction(
            season=season,
            round_number=resolved_round,
            event_name="Australian Grand Prix",
            simulated_iterations=iterations or 12000,
            podium=ranking,
            challengers=ranking,
        )

    def simulate_scenario(
        self,
        season: int,
        round_number: int,
        event_name: str,
        drivers: list[dict[str, object]],
        iterations: int | None = None,
        race_laps: int | None = None,
        dnf_probability_per_car_lap: float | None = None,
        safety_car_probability_per_lap: float | None = None,
        circuit_type: str = "Race",
        weather: dict[str, float] | None = None,
    ) -> ScenarioPrediction:
        ranking: list[DriverPrediction] = []
        for idx, driver in enumerate(drivers, start=1):
            ranking.append(
                DriverPrediction(
                    driver_code=str(driver.get("driver_code", f"DRV{idx:02d}")),
                    driver_name=str(driver.get("driver_name", f"Driver {idx}")),
                    team_name=str(driver.get("team_name", "Unknown")),
                    team_color="#A0A0A0",
                    expected_position=float(idx),
                    win_probability=max(0.0, 0.5 - (idx - 1) * 0.15),
                    podium_probability=max(0.0, 0.8 - (idx - 1) * 0.2),
                )
            )

        return ScenarioPrediction(
            season=season,
            round_number=round_number,
            event_name=event_name,
            simulated_iterations=iterations or 12000,
            race_laps=race_laps or 58,
            dnf_probability_per_car_lap=dnf_probability_per_car_lap or 0.006,
            safety_car_probability_per_lap=safety_car_probability_per_lap or 0.04,
            ranking=ranking,
        )

    def session_telemetry(self, season: int, round_number: int) -> SessionTelemetrySummary:
        return SessionTelemetrySummary(
            season=season,
            round_number=round_number,
            event_name="Australian Grand Prix",
            weather={
                "air_temp": 24.5,
                "track_temp": 36.0,
                "humidity": 55.0,
                "wind_speed": 7.2,
                "rainfall": 0.0,
            },
            drivers=[
                DriverTelemetry(
                    driver_code="VER",
                    average_speed_kph=211.2,
                    avg_lap_time_seconds=82.3,
                    dominant_compound="MEDIUM",
                    stint_count=2,
                )
            ],
        )


@pytest.fixture
def client() -> TestClient:
    def _override_service() -> StubPredictorService:
        return StubPredictorService()

    app.dependency_overrides[get_predictor_service] = _override_service
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
