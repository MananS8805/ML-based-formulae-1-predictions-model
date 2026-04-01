from __future__ import annotations

from pydantic import BaseModel, Field


class PredictionRequest(BaseModel):
    season: int = Field(default=2026, ge=2018)
    round_number: int | None = Field(default=None, ge=1, le=30)
    iterations: int | None = Field(default=100, ge=10)


class DriverPredictionResponse(BaseModel):
    driver_code: str
    driver_name: str
    team_name: str
    team_color_hex: str
    expected_position: float
    win_probability: float
    podium_probability: float


class WinnerPredictionResponse(BaseModel):
    season: int
    round_number: int
    event_name: str
    simulated_iterations: int
    winner: DriverPredictionResponse
    contenders: list[DriverPredictionResponse]


class PodiumPredictionResponse(BaseModel):
    season: int
    round_number: int
    event_name: str
    simulated_iterations: int
    podium: list[DriverPredictionResponse]
    challengers: list[DriverPredictionResponse]


class ScenarioWeatherInput(BaseModel):
    air_temp: float = 25.0
    track_temp: float = 35.0
    humidity: float = 50.0
    wind_speed: float = 8.0
    rainfall: float = 0.0


class ScenarioDriverInput(BaseModel):
    driver_code: str
    driver_name: str
    team_name: str
    grid_position: float
    quali_time_seconds: float | None = None
    dominant_compound: str = "UNKNOWN"
    form_index: float | None = None
    average_speed_kph: float | None = None


class ScenarioPredictionRequest(BaseModel):
    season: int = Field(default=2026, ge=2018)
    round_number: int = Field(default=1, ge=1, le=30)
    event_name: str = Field(default="Custom Scenario")
    iterations: int | None = Field(default=12000, ge=10000)
    race_laps: int = Field(default=58, ge=1, le=120)
    dnf_probability_per_car_lap: float = Field(default=0.006, ge=0.0, le=1.0)
    safety_car_probability_per_lap: float = Field(default=0.04, ge=0.0, le=1.0)
    circuit_type: str = Field(default="Race")
    weather: ScenarioWeatherInput = Field(default_factory=ScenarioWeatherInput)
    drivers: list[ScenarioDriverInput] = Field(min_length=3, max_length=30)


class ScenarioPredictionResponse(BaseModel):
    season: int
    round_number: int
    event_name: str
    simulated_iterations: int
    race_laps: int
    dnf_probability_per_car_lap: float
    safety_car_probability_per_lap: float
    ranking: list[DriverPredictionResponse]
