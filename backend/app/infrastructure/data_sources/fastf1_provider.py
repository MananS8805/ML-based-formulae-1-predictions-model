from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from typing import Any

import numpy as np
import pandas as pd

from app.core.config import Settings
from app.core.exceptions import DataIngestionError
from app.infrastructure.cache.cache_manager import PersistentTTLCache

_FASTF1_LOAD_EXECUTOR = ThreadPoolExecutor(max_workers=4)


class FastF1Provider:
    """Adapter around FastF1 with resilient caching and extraction helpers."""

    def __init__(self, settings: Settings, cache: PersistentTTLCache[Any]) -> None:
        self.settings = settings
        self.cache = cache
        try:
            import fastf1

            fastf1.Cache.enable_cache(str(settings.fastf1_cache_dir))
            self._fastf1 = fastf1
        except Exception as exc:  # pragma: no cover - import guard
            raise DataIngestionError("FastF1 import/cache initialization failed") from exc

    def get_event_schedule(self, season: int) -> pd.DataFrame:
        key = f"fastf1:schedule:{season}"
        return self.cache.get_or_set(key=key, ttl_seconds=60 * 60 * 24, loader=lambda: self._fastf1.get_event_schedule(season, include_testing=False))

    def get_race_session(self, season: int, round_number: int):
        key = f"fastf1:race:{season}:{round_number}"
        return self.cache.get_or_set(
            key=key,
            ttl_seconds=60 * 60 * 6,
            loader=lambda: self._load_standard_session(season, round_number, "R"),
        )

    def get_qualifying_session(self, season: int, round_number: int):
        key = f"fastf1:quali:{season}:{round_number}"
        return self.cache.get_or_set(
            key=key,
            ttl_seconds=60 * 60 * 6,
            loader=lambda: self._load_standard_session(season, round_number, "Q"),
        )

    def get_testing_session(self, season: int, test_number: int = 1, session_number: int = 1):
        key = f"fastf1:testing:{season}:{test_number}:{session_number}"
        return self.cache.get_or_set(
            key=key,
            ttl_seconds=60 * 60 * 24,
            loader=lambda: self._load_testing_session(season, test_number, session_number),
        )

    def _load_standard_session(self, season: int, round_number: int, session_code: str):
        try:
            session = self._fastf1.get_session(season, round_number, session_code)
            self._safe_load(session, timeout_seconds=self.settings.fastf1_load_timeout_seconds)
            return session
        except Exception as exc:
            raise DataIngestionError(
                f"Failed to load FastF1 session {season} round {round_number} ({session_code})"
            ) from exc

    def _load_testing_session(self, season: int, test_number: int, session_number: int):
        try:
            session = self._fastf1.get_testing_session(season, test_number, session_number)
            self._safe_load(session, timeout_seconds=self.settings.fastf1_load_timeout_seconds)
            return session
        except Exception as exc:
            raise DataIngestionError(
                f"Failed to load FastF1 testing session {season} test {test_number} session {session_number}"
            ) from exc

    @staticmethod
    def _safe_load(session, timeout_seconds: int = 15) -> None:
        try:
            future = _FASTF1_LOAD_EXECUTOR.submit(
                session.load,
                laps=True,
                telemetry=False,
                weather=True,
                messages=False,
            )
            future.result(timeout=timeout_seconds)
        except TypeError:
            future = _FASTF1_LOAD_EXECUTOR.submit(
                session.load,
                laps=True,
                telemetry=False,
                weather=True,
            )
            future.result(timeout=timeout_seconds)
        except FuturesTimeoutError as exc:
            raise DataIngestionError(
                f"FastF1 session load timed out after {timeout_seconds}s"
            ) from exc

    @staticmethod
    def weather_summary(session) -> dict[str, float]:
        weather = getattr(session, "weather_data", pd.DataFrame())
        if weather is None or weather.empty:
            return {
                "air_temp": 0.0,
                "track_temp": 0.0,
                "humidity": 0.0,
                "wind_speed": 0.0,
                "rainfall": 0.0,
            }

        return {
            "air_temp": float(weather.get("AirTemp", pd.Series([0.0])).mean()),
            "track_temp": float(weather.get("TrackTemp", pd.Series([0.0])).mean()),
            "humidity": float(weather.get("Humidity", pd.Series([0.0])).mean()),
            "wind_speed": float(weather.get("WindSpeed", pd.Series([0.0])).mean()),
            "rainfall": float(weather.get("Rainfall", pd.Series([0.0])).mean()),
        }

    @staticmethod
    def dominant_compound_by_driver(race_session) -> dict[str, str]:
        laps = getattr(race_session, "laps", pd.DataFrame())
        if laps is None or laps.empty or "Driver" not in laps.columns:
            return {}

        compounds: dict[str, str] = {}
        grouped = laps.groupby("Driver")
        for driver_code, group in grouped:
            compound_series = group.get("Compound", pd.Series(dtype=str)).dropna().astype(str)
            compounds[str(driver_code)] = (
                compound_series.mode().iloc[0] if not compound_series.empty else "UNKNOWN"
            )
        return compounds

    @staticmethod
    def driver_telemetry_snapshot(race_session) -> pd.DataFrame:
        laps = getattr(race_session, "laps", pd.DataFrame())
        if laps is None or laps.empty:
            return pd.DataFrame(
                columns=["driver_code", "avg_lap_time_seconds", "average_speed_kph", "dominant_compound", "stint_count"]
            )

        records: list[dict[str, float | str | int]] = []
        grouped = laps.groupby("Driver") if "Driver" in laps.columns else []
        for driver_code, group in grouped:
            lap_times = group.get("LapTime", pd.Series(dtype="timedelta64[ns]")).dropna()
            average_lap_seconds = float(lap_times.dt.total_seconds().mean()) if not lap_times.empty else 0.0
            avg_speed = float(group.get("SpeedST", pd.Series([np.nan])).fillna(group.get("SpeedI1", pd.Series([0.0]))).mean())
            compound_series = group.get("Compound", pd.Series(dtype=str)).dropna().astype(str)
            dominant_compound = compound_series.mode().iloc[0] if not compound_series.empty else "UNKNOWN"
            stint_count = int(group.get("Stint", pd.Series(dtype=int)).nunique()) if "Stint" in group.columns else 0

            records.append(
                {
                    "driver_code": str(driver_code),
                    "avg_lap_time_seconds": round(average_lap_seconds, 3),
                    "average_speed_kph": round(avg_speed, 3),
                    "dominant_compound": dominant_compound,
                    "stint_count": stint_count,
                }
            )

        return pd.DataFrame.from_records(records)
