from __future__ import annotations

from functools import lru_cache

from app.bootstrap import build_runtime_bundle
from app.application.services.predictor_service import PredictorService


@lru_cache(maxsize=1)
def get_predictor_service() -> PredictorService:
    return build_runtime_bundle().predictor_service
