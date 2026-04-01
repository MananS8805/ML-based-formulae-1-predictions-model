from __future__ import annotations

from typing import Protocol

import pandas as pd

from app.domain.entities.telemetry import SessionTelemetrySummary


class RaceDataProvider(Protocol):
    def build_training_dataset(self, start_year: int, end_year: int) -> pd.DataFrame:
        ...

    def resolve_round_number(self, season: int, round_number: int | None = None) -> int:
        ...

    def build_prediction_frame(self, season: int, round_number: int) -> tuple[pd.DataFrame, dict[str, str | int | float]]:
        ...

    def get_session_telemetry(self, season: int, round_number: int) -> SessionTelemetrySummary:
        ...
