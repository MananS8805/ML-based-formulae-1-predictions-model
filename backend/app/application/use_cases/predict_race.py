from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from app.core.config import Settings
from app.core.exceptions import DataIngestionError, ModelNotTrainedError, PredictionError
from app.core.team_colors import team_color_hex
from app.domain.entities.prediction import (
    DriverPrediction,
    PodiumPrediction,
    ScenarioPrediction,
    WinnerPrediction,
)
from app.domain.interfaces.data_provider import RaceDataProvider
from app.domain.interfaces.model_repository import RaceModelRepository
from app.infrastructure.ml.feature_builder import FeatureBuilder


class RacePredictionUseCase:
    DNF_PROBABILITY_PER_CAR_LAP = 0.006
    SAFETY_CAR_PROBABILITY_PER_LAP = 0.04

    def __init__(
        self,
        settings: Settings,
        data_provider: RaceDataProvider,
        model: RaceModelRepository,
        feature_builder: FeatureBuilder,
    ) -> None:
        self.settings = settings
        self.data_provider = data_provider
        self.model = model
        self.feature_builder = feature_builder
        self._training_dataset_cache: pd.DataFrame | None = None
        self._training_dataset_end_year: int | None = None

    def predict(
        self,
        season: int,
        round_number: int | None,
        iterations: int | None = None,
    ) -> tuple[WinnerPrediction, PodiumPrediction]:
        iterations = max(iterations or self.settings.monte_carlo_iterations, 10)
        self._ensure_model_ready(season)
        training_dataset = self._prepare_training_dataset(season)

        resolved_round = self.data_provider.resolve_round_number(season=season, round_number=round_number)
        prediction_frame, metadata = self.data_provider.build_prediction_frame(season, resolved_round)
        prediction_frame = self._merge_form_context(training_dataset, prediction_frame)
        features = self.feature_builder.prepare_inference_dataset(prediction_frame)

        expected_positions = self.model.predict_expected_positions(features)
        simulation = self._run_monte_carlo(
            expected_positions=expected_positions.to_numpy(dtype=float),
            race_laps=int(metadata.get("race_laps", self.settings.default_race_laps)),
            iterations=iterations,
            residual_std=float(getattr(self.model, "residual_std", 1.5)),
        )

        result = prediction_frame.copy()
        result["expected_position"] = expected_positions
        result["win_probability"] = simulation["win_prob"]
        result["podium_probability"] = simulation["podium_prob"]

        result = result.sort_values("win_probability", ascending=False).reset_index(drop=True)
        winner_candidates = self._to_driver_predictions(result)
        if not winner_candidates:
            raise PredictionError("No driver predictions generated")

        winner_prediction = WinnerPrediction(
            season=season,
            round_number=resolved_round,
            event_name=str(metadata.get("event_name", f"Round {resolved_round}")),
            simulated_iterations=iterations,
            winner=winner_candidates[0],
            contenders=winner_candidates[:10],
        )

        podium_result = result.sort_values("podium_probability", ascending=False).reset_index(drop=True)
        podium_candidates = self._to_driver_predictions(podium_result)
        podium_prediction = PodiumPrediction(
            season=season,
            round_number=resolved_round,
            event_name=str(metadata.get("event_name", f"Round {resolved_round}")),
            simulated_iterations=iterations,
            podium=podium_candidates[:3],
            challengers=podium_candidates[:10],
        )

        return winner_prediction, podium_prediction

    def preload(self, season: int | None = None) -> None:
        preload_season = season or self.settings.preload_season
        self._ensure_model_ready(preload_season)
        self._prepare_training_dataset(preload_season)

        try:
            resolved_round = self.data_provider.resolve_round_number(
                season=preload_season,
                round_number=None,
            )
            self.data_provider.build_prediction_frame(preload_season, resolved_round)
        except DataIngestionError:
            # Keep startup resilient if the next round isn't available yet.
            return

    def simulate_custom_scenario(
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
        iterations = max(iterations or self.settings.monte_carlo_iterations, 10)
        self._ensure_model_ready(season)
        training_dataset = self._prepare_training_dataset(season)

        if not drivers:
            raise PredictionError("Scenario simulation requires at least one driver")

        weather_map = {
            "air_temp": float((weather or {}).get("air_temp", 25.0)),
            "track_temp": float((weather or {}).get("track_temp", 35.0)),
            "humidity": float((weather or {}).get("humidity", 50.0)),
            "wind_speed": float((weather or {}).get("wind_speed", 8.0)),
            "rainfall": float((weather or {}).get("rainfall", 0.0)),
        }

        frame = pd.DataFrame(drivers).copy()
        if frame.empty:
            raise PredictionError("Scenario simulation produced an empty driver frame")

        if "driver_code" not in frame.columns:
            frame["driver_code"] = [f"DRV{i + 1:02d}" for i in range(frame.shape[0])]
        frame["driver_code"] = frame["driver_code"].fillna("").astype(str).str.upper().str.strip()
        frame.loc[frame["driver_code"] == "", "driver_code"] = [f"DRV{i + 1:02d}" for i in range(frame.shape[0])]

        if "driver_name" not in frame.columns:
            frame["driver_name"] = frame["driver_code"]
        frame["driver_name"] = frame["driver_name"].fillna(frame["driver_code"]).astype(str)

        if "team_name" not in frame.columns:
            frame["team_name"] = "Unknown"
        frame["team_name"] = frame["team_name"].fillna("Unknown").astype(str)

        frame["season"] = season
        frame["round_number"] = round_number
        frame["event_name"] = event_name
        frame["circuit_type"] = circuit_type

        for key, value in weather_map.items():
            frame[key] = value

        frame["grid_position"] = pd.to_numeric(frame.get("grid_position"), errors="coerce")
        default_grid = pd.Series(
            np.arange(1, frame.shape[0] + 1, dtype=float),
            index=frame.index,
        )
        frame["grid_position"] = frame["grid_position"].fillna(default_grid)

        frame["quali_time_seconds"] = pd.to_numeric(frame.get("quali_time_seconds"), errors="coerce")
        frame["quali_time_seconds"] = frame["quali_time_seconds"].fillna(frame["grid_position"] * 0.23 + 80.0)

        if "dominant_compound" not in frame.columns:
            frame["dominant_compound"] = "UNKNOWN"
        frame["dominant_compound"] = frame["dominant_compound"].fillna("UNKNOWN").astype(str)

        frame["form_index"] = pd.to_numeric(frame.get("form_index"), errors="coerce")
        frame["average_speed_kph"] = pd.to_numeric(frame.get("average_speed_kph"), errors="coerce")

        frame = self._merge_form_context(training_dataset, frame)
        features = self.feature_builder.prepare_inference_dataset(frame)

        expected_positions = self.model.predict_expected_positions(features)
        simulation = self._run_monte_carlo(
            expected_positions=expected_positions.to_numpy(dtype=float),
            race_laps=max(int(race_laps or self.settings.default_race_laps), 1),
            iterations=iterations,
            residual_std=float(getattr(self.model, "residual_std", 1.5)),
            dnf_probability_per_car_lap=dnf_probability_per_car_lap,
            safety_car_probability_per_lap=safety_car_probability_per_lap,
        )

        result = frame.copy()
        result["expected_position"] = expected_positions
        result["win_probability"] = simulation["win_prob"]
        result["podium_probability"] = simulation["podium_prob"]
        result = result.sort_values("win_probability", ascending=False).reset_index(drop=True)

        ranking = self._to_driver_predictions(result)

        return ScenarioPrediction(
            season=season,
            round_number=round_number,
            event_name=event_name,
            simulated_iterations=iterations,
            race_laps=max(int(race_laps or self.settings.default_race_laps), 1),
            dnf_probability_per_car_lap=float(
                np.clip(
                    self.DNF_PROBABILITY_PER_CAR_LAP if dnf_probability_per_car_lap is None else dnf_probability_per_car_lap,
                    0.0,
                    1.0,
                )
            ),
            safety_car_probability_per_lap=float(
                np.clip(
                    self.SAFETY_CAR_PROBABILITY_PER_LAP
                    if safety_car_probability_per_lap is None
                    else safety_car_probability_per_lap,
                    0.0,
                    1.0,
                )
            ),
            ranking=ranking,
        )

    def _prepare_training_dataset(self, season: int) -> pd.DataFrame:
        end_year = self._resolve_training_end_year(season)
        if (
            self._training_dataset_cache is not None
            and self._training_dataset_end_year == end_year
        ):
            return self._training_dataset_cache

        if not self.settings.training_data_path.exists():
            raise ModelNotTrainedError(
                "Training data artifact missing. Run offline training before serving predictions."
            )

        training_dataset = pd.read_parquet(self.settings.training_data_path)
        if "season" in training_dataset.columns:
            season_values = pd.to_numeric(training_dataset["season"], errors="coerce")
            training_dataset = training_dataset.loc[season_values <= end_year].copy()

        if training_dataset.empty:
            raise PredictionError("No historical dataset available for model training")
        prepared = self.feature_builder.prepare_training_dataset(training_dataset)
        self._training_dataset_cache = prepared
        self._training_dataset_end_year = end_year
        return prepared

    @staticmethod
    def _resolve_training_end_year_for(
        season: int,
        start_year: int,
        configured_end_year: int,
    ) -> int:
        return min(max(season, start_year), configured_end_year)

    def _resolve_training_end_year(self, season: int) -> int:
        return self._resolve_training_end_year_for(
            season=season,
            start_year=self.settings.training_start_year,
            configured_end_year=self.settings.training_end_year,
        )

    def _ensure_model_ready(self, season: int) -> None:
        if self.model.is_trained():
            return

        if self.model.load():
            return

        raise ModelNotTrainedError(
            "Model not initialized. Run offline training to generate the artifact first."
        )

    @staticmethod
    def _merge_form_context(training_dataset: pd.DataFrame, prediction_frame: pd.DataFrame) -> pd.DataFrame:
        latest = (
            training_dataset.sort_values(["season", "round_number"])
            .groupby("driver_code", as_index=False)
            .tail(1)
            [["driver_code", "form_index", "dominant_compound", "average_speed_kph"]]
            .rename(
                columns={
                    "form_index": "historical_form_index",
                    "dominant_compound": "historical_compound",
                    "average_speed_kph": "historical_speed",
                }
            )
        )

        merged = prediction_frame.merge(latest, on="driver_code", how="left")
        form_series = (
            pd.to_numeric(merged["form_index"], errors="coerce")
            if "form_index" in merged.columns
            else pd.Series(np.nan, index=merged.index, dtype=float)
        )
        historical_form = pd.to_numeric(merged.get("historical_form_index"), errors="coerce")
        merged["form_index"] = form_series.fillna(historical_form).fillna(0.5)

        compound_series = (
            merged["dominant_compound"].astype(str)
            if "dominant_compound" in merged.columns
            else pd.Series("UNKNOWN", index=merged.index, dtype=str)
        )
        merged["dominant_compound"] = compound_series.replace({"nan": "UNKNOWN"}).fillna(
            merged.get("historical_compound")
        )

        speed_series = (
            pd.to_numeric(merged["average_speed_kph"], errors="coerce")
            if "average_speed_kph" in merged.columns
            else pd.Series(np.nan, index=merged.index, dtype=float)
        )
        historical_speed = pd.to_numeric(merged.get("historical_speed"), errors="coerce")
        merged["average_speed_kph"] = speed_series.fillna(historical_speed)
        return merged.drop(columns=["historical_form_index", "historical_compound", "historical_speed"], errors="ignore")

    def _run_monte_carlo(
        self,
        expected_positions: np.ndarray,
        race_laps: int,
        iterations: int,
        residual_std: float,
        dnf_probability_per_car_lap: float | None = None,
        safety_car_probability_per_lap: float | None = None,
    ) -> dict[str, np.ndarray]:
        n_drivers = expected_positions.shape[0]
        if n_drivers == 0:
            raise PredictionError("No drivers available for Monte Carlo simulation")

        dnf_per_lap = float(
            np.clip(
                self.DNF_PROBABILITY_PER_CAR_LAP if dnf_probability_per_car_lap is None else dnf_probability_per_car_lap,
                0.0,
                1.0,
            )
        )
        safety_car_per_lap = float(
            np.clip(
                self.SAFETY_CAR_PROBABILITY_PER_LAP
                if safety_car_probability_per_lap is None
                else safety_car_probability_per_lap,
                0.0,
                1.0,
            )
        )

        dnf_probability = 1.0 - (1.0 - dnf_per_lap) ** max(race_laps, 1)
        safety_car_probability = 1.0 - (1.0 - safety_car_per_lap) ** max(race_laps, 1)

        position_noise = max(residual_std, 0.9)
        grid_influence_noise = np.clip(expected_positions / max(expected_positions.max(), 1.0), 0.0, 1.0)
        scale = position_noise + 0.5 * grid_influence_noise

        sampled_positions = np.random.normal(
            loc=expected_positions,
            scale=scale,
            size=(iterations, n_drivers),
        )

        if safety_car_probability > 0.0:
            safety_car_mask = np.random.random(iterations) < safety_car_probability
            safety_car_count = int(np.count_nonzero(safety_car_mask))
            if safety_car_count > 0:
                sampled_positions[safety_car_mask] += np.random.normal(
                    0.0,
                    1.5,
                    size=(safety_car_count, n_drivers),
                )

        if dnf_probability > 0.0:
            dnf_mask = np.random.random((iterations, n_drivers)) < dnf_probability
            dnf_count = int(np.count_nonzero(dnf_mask))
            if dnf_count > 0:
                sampled_positions[dnf_mask] = 30.0 + np.random.random(dnf_count) * 5.0

        finish_order = np.argsort(sampled_positions, axis=1)
        winners = finish_order[:, 0]
        podium_positions = finish_order[:, : min(3, n_drivers)].reshape(-1)

        winner_counts = np.bincount(winners, minlength=n_drivers).astype(float)
        podium_counts = np.bincount(podium_positions, minlength=n_drivers).astype(float)

        return {
            "win_prob": winner_counts / iterations,
            "podium_prob": podium_counts / iterations,
        }

    @staticmethod
    def _to_driver_predictions(frame: pd.DataFrame) -> list[DriverPrediction]:
        predictions: list[DriverPrediction] = []
        for _, row in frame.iterrows():
            team_name = str(row.get("team_name", "Unknown"))
            predictions.append(
                DriverPrediction(
                    driver_code=str(row.get("driver_code", "UNK")),
                    driver_name=str(row.get("driver_name", row.get("driver_code", "Unknown"))),
                    team_name=team_name,
                    team_color=team_color_hex(team_name),
                    expected_position=float(row.get("expected_position", 20.0)),
                    win_probability=float(row.get("win_probability", 0.0)),
                    podium_probability=float(row.get("podium_probability", 0.0)),
                )
            )
        return predictions
