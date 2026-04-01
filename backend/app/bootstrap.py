from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.application.services.predictor_service import PredictorService
from app.application.use_cases.predict_race import RacePredictionUseCase
from app.application.use_cases.session_telemetry import SessionTelemetryUseCase
from app.core.config import Settings, get_settings
from app.domain.interfaces.data_provider import RaceDataProvider
from app.infrastructure.cache.cache_manager import PersistentTTLCache
from app.infrastructure.data_sources.ergast_provider import ErgastProvider
from app.infrastructure.data_sources.fastf1_provider import FastF1Provider
from app.infrastructure.ml.feature_builder import FeatureBuilder
from app.infrastructure.ml.xgboost_model import XGBoostPositionModel
from app.infrastructure.repositories.race_repository import RaceRepository


@dataclass(frozen=True)
class RuntimeBundle:
    settings: Settings
    cache: PersistentTTLCache[Any]
    fastf1_provider: FastF1Provider
    ergast_provider: ErgastProvider
    repository: RaceDataProvider
    feature_builder: FeatureBuilder
    model: XGBoostPositionModel
    prediction_use_case: RacePredictionUseCase
    telemetry_use_case: SessionTelemetryUseCase
    predictor_service: PredictorService


def build_runtime_bundle(settings: Settings | None = None) -> RuntimeBundle:
    resolved_settings = settings or get_settings()
    cache: PersistentTTLCache[Any] = PersistentTTLCache(root_dir=resolved_settings.app_cache_dir)

    fastf1_provider = FastF1Provider(settings=resolved_settings, cache=cache)
    ergast_provider = ErgastProvider(settings=resolved_settings, cache=cache)

    repository: RaceDataProvider = RaceRepository(
        settings=resolved_settings,
        cache=cache,
        fastf1_provider=fastf1_provider,
        ergast_provider=ergast_provider,
    )

    feature_builder = FeatureBuilder()
    model = XGBoostPositionModel(settings=resolved_settings)

    prediction_use_case = RacePredictionUseCase(
        settings=resolved_settings,
        data_provider=repository,
        model=model,
        feature_builder=feature_builder,
    )
    telemetry_use_case = SessionTelemetryUseCase(data_provider=repository)

    predictor_service = PredictorService(
        prediction_use_case=prediction_use_case,
        telemetry_use_case=telemetry_use_case,
        cache=cache,
        settings=resolved_settings,
    )

    return RuntimeBundle(
        settings=resolved_settings,
        cache=cache,
        fastf1_provider=fastf1_provider,
        ergast_provider=ergast_provider,
        repository=repository,
        feature_builder=feature_builder,
        model=model,
        prediction_use_case=prediction_use_case,
        telemetry_use_case=telemetry_use_case,
        predictor_service=predictor_service,
    )
