from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_predictor_service
from app.api.schemas.prediction import (
    DriverPredictionResponse,
    PodiumPredictionResponse,
    PredictionRequest,
    ScenarioPredictionRequest,
    ScenarioPredictionResponse,
    WinnerPredictionResponse,
)
from app.application.services.predictor_service import PredictorService
from app.domain.entities.prediction import DriverPrediction

router = APIRouter(prefix="/predict", tags=["Prediction"])


def _driver_to_response(driver: DriverPrediction) -> DriverPredictionResponse:
    return DriverPredictionResponse(
        driver_code=driver.driver_code,
        driver_name=driver.driver_name,
        team_name=driver.team_name,
        team_color_hex=driver.team_color,
        expected_position=round(driver.expected_position, 3),
        win_probability=round(driver.win_probability, 6),
        podium_probability=round(driver.podium_probability, 6),
    )


@router.post("/winner", response_model=WinnerPredictionResponse)
def predict_winner(
    payload: PredictionRequest,
    service: PredictorService = Depends(get_predictor_service),
) -> WinnerPredictionResponse:
    prediction = service.predict_winner(
        season=payload.season,
        round_number=payload.round_number,
        iterations=payload.iterations,
    )
    return WinnerPredictionResponse(
        season=prediction.season,
        round_number=prediction.round_number,
        event_name=prediction.event_name,
        simulated_iterations=prediction.simulated_iterations,
        winner=_driver_to_response(prediction.winner),
        contenders=[_driver_to_response(driver) for driver in prediction.contenders],
    )


@router.post("/podium", response_model=PodiumPredictionResponse)
def predict_podium(
    payload: PredictionRequest,
    service: PredictorService = Depends(get_predictor_service),
) -> PodiumPredictionResponse:
    prediction = service.predict_podium(
        season=payload.season,
        round_number=payload.round_number,
        iterations=payload.iterations,
    )
    return PodiumPredictionResponse(
        season=prediction.season,
        round_number=prediction.round_number,
        event_name=prediction.event_name,
        simulated_iterations=prediction.simulated_iterations,
        podium=[_driver_to_response(driver) for driver in prediction.podium],
        challengers=[_driver_to_response(driver) for driver in prediction.challengers],
    )


@router.post("/scenario", response_model=ScenarioPredictionResponse)
def predict_scenario(
    payload: ScenarioPredictionRequest,
    service: PredictorService = Depends(get_predictor_service),
) -> ScenarioPredictionResponse:
    scenario = service.simulate_scenario(
        season=payload.season,
        round_number=payload.round_number,
        event_name=payload.event_name,
        drivers=[driver.model_dump() for driver in payload.drivers],
        iterations=payload.iterations,
        race_laps=payload.race_laps,
        dnf_probability_per_car_lap=payload.dnf_probability_per_car_lap,
        safety_car_probability_per_lap=payload.safety_car_probability_per_lap,
        circuit_type=payload.circuit_type,
        weather=payload.weather.model_dump(),
    )
    return ScenarioPredictionResponse(
        season=scenario.season,
        round_number=scenario.round_number,
        event_name=scenario.event_name,
        simulated_iterations=scenario.simulated_iterations,
        race_laps=scenario.race_laps,
        dnf_probability_per_car_lap=scenario.dnf_probability_per_car_lap,
        safety_car_probability_per_lap=scenario.safety_car_probability_per_lap,
        ranking=[_driver_to_response(driver) for driver in scenario.ranking],
    )
