from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    app_name: str
    default_season: int
    training_start_year: int
    training_end_year: int
    feature_version: str
    monte_carlo_iterations: int
    force_retrain_model: bool
    enable_startup_preload: bool
    preload_season: int
    require_startup_artifacts: bool
    fastf1_cache_dir: Path
    app_cache_dir: Path
    artifacts_dir: Path
    model_artifact_path: Path
    training_data_path: Path
    model_metadata_path: Path
    ergast_base_url: str
    ergast_cache_path: Path
    request_timeout_seconds: int
    fastf1_load_timeout_seconds: int
    prediction_response_ttl_seconds: int
    default_race_laps: int


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    backend_root = Path(__file__).resolve().parents[2]
    cache_root = backend_root / ".cache"
    artifacts_dir = Path(os.getenv("ARTIFACTS_DIR", str(backend_root / "artifacts")))
    default_season = int(os.getenv("DEFAULT_SEASON", "2026"))

    settings = Settings(
        app_name=os.getenv("APP_NAME", "F1 Predictor API"),
        default_season=default_season,
        training_start_year=int(os.getenv("TRAINING_START_YEAR", "2018")),
        training_end_year=int(os.getenv("TRAINING_END_YEAR", "2025")),
        feature_version=os.getenv("FEATURE_VERSION", "v1"),
        monte_carlo_iterations=int(os.getenv("MONTE_CARLO_ITERATIONS", "12000")),
        force_retrain_model=_env_bool("FORCE_RETRAIN_MODEL", False),
        enable_startup_preload=_env_bool("ENABLE_STARTUP_PRELOAD", True),
        preload_season=int(os.getenv("PRELOAD_SEASON", str(default_season))),
        require_startup_artifacts=_env_bool("REQUIRE_STARTUP_ARTIFACTS", True),
        fastf1_cache_dir=Path(os.getenv("FASTF1_CACHE_DIR", str(cache_root / "fastf1"))),
        app_cache_dir=Path(os.getenv("APP_CACHE_DIR", str(cache_root / "app"))),
        artifacts_dir=artifacts_dir,
        model_artifact_path=Path(os.getenv("MODEL_ARTIFACT_PATH", str(artifacts_dir / "xgb_race_predictor.joblib"))),
        training_data_path=Path(os.getenv("TRAINING_DATA_PATH", str(artifacts_dir / "training_data.parquet"))),
        model_metadata_path=Path(os.getenv("MODEL_METADATA_PATH", str(artifacts_dir / "model_metadata.json"))),
        ergast_base_url=os.getenv("ERGAST_BASE_URL", "https://ergast.com/api/f1"),
        ergast_cache_path=Path(os.getenv("ERGAST_CACHE_PATH", str(cache_root / "ergast" / "ergast_cache"))),
        request_timeout_seconds=int(os.getenv("REQUEST_TIMEOUT_SECONDS", "10")),
        fastf1_load_timeout_seconds=int(os.getenv("FASTF1_LOAD_TIMEOUT_SECONDS", "15")),
        prediction_response_ttl_seconds=int(os.getenv("PREDICTION_RESPONSE_TTL_SECONDS", "300")),
        default_race_laps=int(os.getenv("DEFAULT_RACE_LAPS", "58")),
    )

    settings.fastf1_cache_dir.mkdir(parents=True, exist_ok=True)
    settings.app_cache_dir.mkdir(parents=True, exist_ok=True)
    settings.artifacts_dir.mkdir(parents=True, exist_ok=True)
    settings.model_artifact_path.parent.mkdir(parents=True, exist_ok=True)
    settings.ergast_cache_path.parent.mkdir(parents=True, exist_ok=True)
    return settings
