from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any

import pandas as pd

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.bootstrap import build_runtime_bundle
from app.core.config import get_settings
from scripts._common import parse_seasons_argument, utc_now_iso

logger = logging.getLogger(__name__)


def _save_metadata(
    metadata_path: Path,
    seasons: list[int],
    training_data: pd.DataFrame,
    feature_version: str,
) -> dict[str, Any]:
    race_dates = pd.to_datetime(training_data.get("race_date"), errors="coerce", utc=True)
    last_race_date = race_dates.max()
    metadata: dict[str, Any] = {
        "trained_at": utc_now_iso(),
        "seasons": seasons,
        "n_samples": int(training_data.shape[0]),
        "feature_version": feature_version,
        "last_race_date": None if pd.isna(last_race_date) else last_race_date.isoformat().replace("+00:00", "Z"),
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def train_model_offline(seasons: list[int]) -> dict[str, Any]:
    settings = get_settings()
    bundle = build_runtime_bundle(settings=settings)

    start_year = min(seasons)
    end_year = max(seasons)
    logger.info("Collecting historical training data for %s-%s", start_year, end_year)
    raw_training_data = bundle.repository.build_training_dataset(start_year, end_year)
    if "season" in raw_training_data.columns:
        raw_training_data = raw_training_data.loc[raw_training_data["season"].isin(seasons)].copy()

    if raw_training_data.empty:
        raise RuntimeError("Offline training produced an empty dataset.")

    raw_training_data.to_parquet(settings.training_data_path, index=False)

    prepared_training_data = bundle.feature_builder.prepare_training_dataset(raw_training_data)
    logger.info("Training XGBoost model on %s samples", prepared_training_data.shape[0])
    bundle.model.train(prepared_training_data)
    bundle.model.save()

    metadata = _save_metadata(
        metadata_path=settings.model_metadata_path,
        seasons=sorted(seasons),
        training_data=raw_training_data,
        feature_version=settings.feature_version,
    )
    logger.info("Model artifact saved to %s", settings.model_artifact_path)
    return metadata


def main() -> int:
    parser = argparse.ArgumentParser(description="Train the F1 prediction model offline.")
    parser.add_argument(
        "--seasons",
        default=f"{get_settings().training_start_year}-{get_settings().training_end_year}",
        help="Season range like 2018-2025 or comma list like 2023,2024,2025.",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    seasons = parse_seasons_argument(args.seasons)
    metadata = train_model_offline(seasons=seasons)
    logger.info("Training complete: %s", json.dumps(metadata))
    return 0


if __name__ == "__main__":  # pragma: no cover - operational entry point
    raise SystemExit(main())
