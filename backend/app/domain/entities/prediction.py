from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class DriverPrediction:
    driver_code: str
    driver_name: str
    team_name: str
    team_color: str
    expected_position: float
    win_probability: float
    podium_probability: float


@dataclass(slots=True)
class WinnerPrediction:
    season: int
    round_number: int
    event_name: str
    simulated_iterations: int
    winner: DriverPrediction
    contenders: list[DriverPrediction]


@dataclass(slots=True)
class PodiumPrediction:
    season: int
    round_number: int
    event_name: str
    simulated_iterations: int
    podium: list[DriverPrediction]
    challengers: list[DriverPrediction]


@dataclass(slots=True)
class ScenarioPrediction:
    season: int
    round_number: int
    event_name: str
    simulated_iterations: int
    race_laps: int
    dnf_probability_per_car_lap: float
    safety_car_probability_per_lap: float
    ranking: list[DriverPrediction]
