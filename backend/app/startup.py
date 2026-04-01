from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from app.api.dependencies import get_predictor_service
from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


def _isoformat_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_model_metadata(settings: Settings | None = None) -> dict[str, Any]:
    resolved_settings = settings or get_settings()
    path = resolved_settings.model_metadata_path
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def validate_artifacts(settings: Settings | None = None, strict: bool | None = None) -> list[Path]:
    resolved_settings = settings or get_settings()
    enforce = resolved_settings.require_startup_artifacts if strict is None else strict

    required_files = [
        resolved_settings.model_artifact_path,
        resolved_settings.training_data_path,
        resolved_settings.model_metadata_path,
    ]
    missing = [path for path in required_files if not path.exists()]
    if missing and enforce:
        missing_text = ", ".join(str(path) for path in missing)
        raise RuntimeError(f"Missing artifacts: {missing_text}")

    metadata = read_model_metadata(resolved_settings)
    trained_at_raw = metadata.get("trained_at")
    if trained_at_raw:
        trained_at = datetime.fromisoformat(str(trained_at_raw).replace("Z", "+00:00"))
        age = datetime.now(timezone.utc) - trained_at.astimezone(timezone.utc)
        if age > timedelta(days=14):
            logger.warning(
                "Model artifact is stale (trained_at=%s). Consider retraining.",
                _isoformat_utc(trained_at),
            )

    return missing


def preload_model(season: int | None = None) -> None:
    service = get_predictor_service()
    service.preload(season=season)


def main() -> int:
    settings = get_settings()
    validate_artifacts(settings=settings, strict=True)
    preload_model(season=settings.preload_season)
    logger.info("Backend ready for inference.")
    return 0
