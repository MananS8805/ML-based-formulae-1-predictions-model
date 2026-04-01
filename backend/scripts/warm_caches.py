from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.bootstrap import build_runtime_bundle
from app.core.config import get_settings
from app.core.exceptions import DataIngestionError, ModelNotTrainedError
from scripts._common import parse_seasons_argument

logger = logging.getLogger(__name__)


def warm_fastf1_cache(seasons: list[int]) -> None:
    bundle = build_runtime_bundle()
    repository = bundle.repository
    fastf1_provider = bundle.fastf1_provider

    for season in seasons:
        try:
            schedule = fastf1_provider.get_event_schedule(season)
        except DataIngestionError as exc:
            logger.warning("Skipping season %s schedule warmup: %s", season, exc)
            continue

        completed = repository._filter_completed_events(schedule)  # type: ignore[attr-defined]
        for _, event in completed.iterrows():
            round_number = repository._safe_int(event.get("RoundNumber"), fallback=0)  # type: ignore[attr-defined]
            if round_number <= 0:
                continue

            try:
                fastf1_provider.get_race_session(season, round_number)
            except DataIngestionError as exc:
                logger.warning("Skip race cache warmup %s R%s: %s", season, round_number, exc)

            try:
                fastf1_provider.get_qualifying_session(season, round_number)
            except DataIngestionError as exc:
                logger.warning("Skip quali cache warmup %s R%s: %s", season, round_number, exc)


def warm_app_cache(preload_season: int | None = None) -> None:
    settings = get_settings()
    bundle = build_runtime_bundle(settings=settings)

    bundle.repository.build_training_dataset(
        start_year=settings.training_start_year,
        end_year=settings.training_end_year,
    )
    bundle.repository._extract_testing_pace(settings.preload_season)  # type: ignore[attr-defined]

    season = preload_season or settings.preload_season
    try:
        next_round = bundle.repository.resolve_round_number(season=season, round_number=None)
        bundle.repository.build_prediction_frame(season=season, round_number=next_round)
    except DataIngestionError as exc:
        logger.warning("Prediction frame warmup skipped: %s", exc)

    try:
        bundle.predictor_service.preload(season=season)
    except ModelNotTrainedError as exc:
        logger.warning("Model preload skipped: %s", exc)


def main() -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Warm FastF1 and application caches.")
    parser.add_argument(
        "--seasons",
        default=f"{settings.training_start_year}-{settings.training_end_year}",
        help="Season range like 2018-2025 or comma list.",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    seasons = parse_seasons_argument(args.seasons)
    warm_fastf1_cache(seasons)
    warm_app_cache(preload_season=settings.preload_season)
    logger.info("Cache warmup complete.")
    return 0


if __name__ == "__main__":  # pragma: no cover - operational entry point
    raise SystemExit(main())
