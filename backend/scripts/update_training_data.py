from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.bootstrap import build_runtime_bundle
from app.core.config import get_settings
from scripts.train_model_offline import train_model_offline

logger = logging.getLogger(__name__)


def update_training_data(retrain_threshold: int = 3) -> dict[str, int]:
    settings = get_settings()
    if not settings.training_data_path.exists():
        logger.info("Training parquet missing. Running full offline training.")
        train_model_offline(
            seasons=list(range(settings.training_start_year, settings.training_end_year + 1))
        )
        return {"new_rows": 0, "new_races": 0}

    existing = pd.read_parquet(settings.training_data_path)
    existing_dates = pd.to_datetime(existing.get("race_date"), errors="coerce", utc=True)
    last_race_date = existing_dates.max()

    bundle = build_runtime_bundle(settings=settings)
    repository = bundle.repository
    new_frames: list[pd.DataFrame] = []

    for season in range(settings.training_start_year, settings.training_end_year + 1):
        schedule = bundle.fastf1_provider.get_event_schedule(season)
        completed = repository._filter_completed_events(schedule)  # type: ignore[attr-defined]
        for _, event in completed.iterrows():
            event_date = repository._event_session_datetime(  # type: ignore[attr-defined]
                event_row=event,
                session_keywords=("race",),
            )
            if not pd.isna(last_race_date) and not pd.isna(event_date) and event_date <= last_race_date:
                continue

            round_number = repository._safe_int(event.get("RoundNumber"), fallback=0)  # type: ignore[attr-defined]
            if round_number <= 0:
                continue

            frame = repository._build_event_training_frame(season, round_number, event)  # type: ignore[attr-defined]
            if not frame.empty:
                new_frames.append(frame)

    if not new_frames:
        logger.info("No new races detected.")
        return {"new_rows": 0, "new_races": 0}

    new_data = pd.concat(new_frames, ignore_index=True)
    updated = pd.concat([existing, new_data], ignore_index=True)
    updated = updated.drop_duplicates(subset=["season", "round_number", "driver_code"], keep="last")
    updated.to_parquet(settings.training_data_path, index=False)

    new_race_count = int(new_data[["season", "round_number"]].drop_duplicates().shape[0])
    if new_race_count >= retrain_threshold:
        seasons = sorted(updated["season"].dropna().astype(int).unique().tolist())
        logger.info("Detected %s new races. Retraining model.", new_race_count)
        train_model_offline(seasons=seasons)
    else:
        logger.info("Detected %s new races. Retraining skipped.", new_race_count)

    return {"new_rows": int(new_data.shape[0]), "new_races": new_race_count}


def main() -> int:
    parser = argparse.ArgumentParser(description="Append new races to the training parquet.")
    parser.add_argument("--retrain-threshold", type=int, default=3)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    result = update_training_data(retrain_threshold=max(args.retrain_threshold, 1))
    logger.info("Update result: %s", result)
    return 0


if __name__ == "__main__":  # pragma: no cover - operational entry point
    raise SystemExit(main())
