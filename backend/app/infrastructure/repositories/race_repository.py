from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd

from app.core.circuit_types import classify_circuit
from app.core.config import Settings
from app.core.exceptions import DataIngestionError
from app.domain.entities.telemetry import DriverTelemetry, SessionTelemetrySummary
from app.domain.interfaces.data_provider import RaceDataProvider
from app.domain.services.form_index import add_weighted_form_index
from app.infrastructure.cache.cache_manager import PersistentTTLCache
from app.infrastructure.data_sources.ergast_provider import ErgastProvider
from app.infrastructure.data_sources.fastf1_provider import FastF1Provider


class RaceRepository(RaceDataProvider):
    def __init__(
        self,
        settings: Settings,
        cache: PersistentTTLCache[Any],
        fastf1_provider: FastF1Provider,
        ergast_provider: ErgastProvider,
    ) -> None:
        self.settings = settings
        self.cache = cache
        self.fastf1_provider = fastf1_provider
        self.ergast_provider = ergast_provider

    def build_training_dataset(self, start_year: int, end_year: int) -> pd.DataFrame:
        cache_key = f"dataset:training:{start_year}:{end_year}"
        return self.cache.get_or_set(
            key=cache_key,
            ttl_seconds=60 * 60 * 24 * 30,
            loader=lambda: self._build_training_dataset_uncached(start_year, end_year),
        )

    def _build_training_dataset_uncached(self, start_year: int, end_year: int) -> pd.DataFrame:
        event_frames: list[pd.DataFrame] = []

        for season in range(start_year, end_year + 1):
            try:
                schedule = self.fastf1_provider.get_event_schedule(season)
            except DataIngestionError:
                continue

            if schedule is None or schedule.empty:
                continue

            schedule = self._filter_completed_events(schedule)
            if schedule.empty:
                continue

            for _, event in schedule.iterrows():
                round_number = self._safe_int(event.get("RoundNumber"), fallback=0)
                if round_number <= 0:
                    continue

                event_frame = self._build_event_training_frame(season, round_number, event)
                if not event_frame.empty:
                    event_frames.append(event_frame)

        if not event_frames:
            return pd.DataFrame()

        dataset = pd.concat(event_frames, ignore_index=True)
        dataset = add_weighted_form_index(dataset)
        return dataset

    def _build_event_training_frame(self, season: int, round_number: int, event_row: pd.Series) -> pd.DataFrame:
        try:
            race_session = self.fastf1_provider.get_race_session(season, round_number)
        except DataIngestionError:
            race_session = None

        race_results = self._extract_race_results_fastf1(race_session)
        if race_results.empty:
            try:
                race_results = self.ergast_provider.get_race_results(season, round_number)
            except DataIngestionError:
                race_results = pd.DataFrame()

        if race_results.empty:
            return pd.DataFrame()

        try:
            qualifying_session = self.fastf1_provider.get_qualifying_session(season, round_number)
            qualifying_frame = self._extract_quali_results_fastf1(qualifying_session)
        except DataIngestionError:
            qualifying_frame = pd.DataFrame()

        if qualifying_frame.empty:
            try:
                qualifying_frame = self.ergast_provider.get_qualifying_results(season, round_number)
            except DataIngestionError:
                qualifying_frame = pd.DataFrame()

        if not qualifying_frame.empty:
            merge_columns = [column for column in ["driver_code", "quali_time_seconds", "grid_position"] if column in qualifying_frame.columns]
            race_results = race_results.merge(
                qualifying_frame[merge_columns],
                on="driver_code",
                how="left",
                suffixes=("", "_quali"),
            )
            if "grid_position_quali" in race_results.columns:
                race_results["grid_position"] = race_results["grid_position"].fillna(race_results["grid_position_quali"])
                race_results.drop(columns=["grid_position_quali"], inplace=True)

        compounds = self.fastf1_provider.dominant_compound_by_driver(race_session) if race_session else {}
        telemetry = self.fastf1_provider.driver_telemetry_snapshot(race_session) if race_session else pd.DataFrame()
        weather = self.fastf1_provider.weather_summary(race_session) if race_session else {
            "air_temp": 0.0,
            "track_temp": 0.0,
            "humidity": 0.0,
            "wind_speed": 0.0,
            "rainfall": 0.0,
        }

        race_results["season"] = season
        race_results["round_number"] = round_number
        race_results["event_name"] = str(event_row.get("EventName", f"Round {round_number}"))
        race_results["race_date"] = self._event_session_datetime(
            event_row=event_row,
            session_keywords=("race",),
        )
        race_results["circuit_type"] = classify_circuit(
            str(event_row.get("EventName", "")),
            str(event_row.get("Location", "")),
        )
        race_results["dominant_compound"] = race_results["driver_code"].map(compounds).fillna("UNKNOWN")

        for weather_key, weather_value in weather.items():
            race_results[weather_key] = weather_value

        if not telemetry.empty:
            race_results = race_results.merge(telemetry, on="driver_code", how="left")
        else:
            race_results["avg_lap_time_seconds"] = np.nan
            race_results["average_speed_kph"] = np.nan
            race_results["stint_count"] = np.nan

        race_results["grid_position"] = pd.to_numeric(race_results["grid_position"], errors="coerce").fillna(20.0)
        race_results["finish_position"] = pd.to_numeric(race_results["finish_position"], errors="coerce").fillna(20.0)
        race_results["quali_time_seconds"] = pd.to_numeric(race_results.get("quali_time_seconds"), errors="coerce")
        race_results["quali_time_seconds"] = race_results["quali_time_seconds"].fillna(
            race_results["grid_position"] * 0.25 + 80.0
        )
        return race_results

    def build_prediction_frame(self, season: int, round_number: int) -> tuple[pd.DataFrame, dict[str, str | int | float]]:
        cache_key = f"dataset:predict:{season}:{round_number}"
        return self.cache.get_or_set(
            key=cache_key,
            ttl_seconds=60 * 60 * 2,
            loader=lambda: self._build_prediction_frame_uncached(season, round_number),
        )

    def _build_prediction_frame_uncached(self, season: int, round_number: int) -> tuple[pd.DataFrame, dict[str, str | int | float]]:
        schedule = self.fastf1_provider.get_event_schedule(season)
        event_row = self._find_event_row(schedule, round_number)
        event_name = str(event_row.get("EventName", f"Round {round_number}"))

        qualifying_frame = pd.DataFrame()
        if self._qualifying_is_available(event_row=event_row, schedule=schedule):
            try:
                qualifying_session = self.fastf1_provider.get_qualifying_session(season, round_number)
                qualifying_frame = self._extract_quali_results_fastf1(qualifying_session)
            except DataIngestionError:
                pass

        if qualifying_frame.empty:
            try:
                qualifying_frame = self.ergast_provider.get_qualifying_results(season, round_number)
            except DataIngestionError:
                qualifying_frame = pd.DataFrame()

        if qualifying_frame.empty:
            qualifying_frame = self._fallback_roster_for_prediction(season)

        if qualifying_frame.empty:
            raise DataIngestionError(
                f"No qualifying or roster data available to predict {season} round {round_number}"
            )

        weather = {
            "air_temp": 24.0,
            "track_temp": 34.0,
            "humidity": 48.0,
            "wind_speed": 7.5,
            "rainfall": 0.0,
        }
        race_laps = self.settings.default_race_laps
        race_session = None
        if self._event_is_completed(event_row=event_row, schedule=schedule):
            try:
                race_session = self.fastf1_provider.get_race_session(season, round_number)
                weather = self.fastf1_provider.weather_summary(race_session)
                if hasattr(race_session, "total_laps") and race_session.total_laps:
                    race_laps = int(race_session.total_laps)
            except DataIngestionError:
                race_session = None

        testing_pace = self._extract_testing_pace(season)

        frame = qualifying_frame.copy()
        frame["season"] = season
        frame["round_number"] = round_number
        frame["event_name"] = event_name
        frame["circuit_type"] = classify_circuit(
            str(event_row.get("EventName", "")),
            str(event_row.get("Location", "")),
        )
        frame["dominant_compound"] = frame.get("dominant_compound", "UNKNOWN")

        for weather_key, weather_value in weather.items():
            frame[weather_key] = weather_value

        if not testing_pace.empty:
            frame = frame.merge(testing_pace, on="driver_code", how="left")
        else:
            frame["average_speed_kph"] = np.nan

        frame["grid_position"] = pd.to_numeric(frame.get("grid_position"), errors="coerce")
        default_grid = pd.Series(
            np.arange(1, frame.shape[0] + 1, dtype=float),
            index=frame.index,
        )
        frame["grid_position"] = frame["grid_position"].fillna(default_grid)
        frame["quali_time_seconds"] = pd.to_numeric(frame.get("quali_time_seconds"), errors="coerce")
        frame["quali_time_seconds"] = frame["quali_time_seconds"].fillna(frame["grid_position"] * 0.23 + 80.0)

        metadata: dict[str, str | int | float] = {
            "season": season,
            "round_number": round_number,
            "event_name": event_name,
            "race_laps": race_laps,
        }
        return frame, metadata

    def resolve_round_number(self, season: int, round_number: int | None = None) -> int:
        if round_number is not None:
            return max(int(round_number), 1)

        schedule = self.fastf1_provider.get_event_schedule(season)
        if schedule is None or schedule.empty:
            return 1

        date_column = self._select_event_date_column(schedule)
        round_col = pd.to_numeric(schedule.get("RoundNumber"), errors="coerce").fillna(0).astype(int)
        valid_rows = schedule.loc[round_col > 0].copy()
        if valid_rows.empty:
            return 1

        if date_column is None:
            return int(round_col.loc[round_col > 0].min())

        event_dates = pd.to_datetime(valid_rows[date_column], errors="coerce", utc=True)
        valid_rows["__event_date_utc"] = event_dates
        valid_rows["__round_number"] = pd.to_numeric(valid_rows["RoundNumber"], errors="coerce").fillna(0).astype(int)

        now_utc = datetime.now(timezone.utc)
        upcoming = valid_rows.loc[valid_rows["__event_date_utc"] >= now_utc]
        if not upcoming.empty:
            next_row = upcoming.sort_values("__event_date_utc", ascending=True).iloc[0]
            return int(next_row["__round_number"])

        return int(valid_rows["__round_number"].max())

    def get_session_telemetry(self, season: int, round_number: int) -> SessionTelemetrySummary:
        schedule = self.fastf1_provider.get_event_schedule(season)
        event_row = self._find_event_row(schedule, round_number)

        race_session = self.fastf1_provider.get_race_session(season, round_number)
        weather = self.fastf1_provider.weather_summary(race_session)
        telemetry_frame = self.fastf1_provider.driver_telemetry_snapshot(race_session)

        drivers: list[DriverTelemetry] = []
        for _, row in telemetry_frame.iterrows():
            drivers.append(
                DriverTelemetry(
                    driver_code=str(row.get("driver_code", "UNK")),
                    average_speed_kph=float(row.get("average_speed_kph", 0.0)),
                    avg_lap_time_seconds=float(row.get("avg_lap_time_seconds", 0.0)),
                    dominant_compound=str(row.get("dominant_compound", "UNKNOWN")),
                    stint_count=int(row.get("stint_count", 0)),
                )
            )

        return SessionTelemetrySummary(
            season=season,
            round_number=round_number,
            event_name=str(event_row.get("EventName", f"Round {round_number}")),
            weather={key: round(value, 3) for key, value in weather.items()},
            drivers=drivers,
        )

    def _extract_race_results_fastf1(self, race_session: Any | None) -> pd.DataFrame:
        if race_session is None:
            return pd.DataFrame()

        results = getattr(race_session, "results", pd.DataFrame())
        if results is None or results.empty:
            return pd.DataFrame()

        records: list[dict[str, Any]] = []
        for _, row in results.iterrows():
            driver_code = self._coalesce(
                row.get("Abbreviation"),
                row.get("DriverNumber"),
                row.get("BroadcastName"),
                default="UNK",
            )
            driver_name = self._coalesce(
                row.get("FullName"),
                f"{row.get('FirstName', '')} {row.get('LastName', '')}".strip(),
                row.get("BroadcastName"),
                default=str(driver_code),
            )
            team_name = self._coalesce(row.get("TeamName"), row.get("TeamId"), default="Unknown")
            records.append(
                {
                    "driver_code": str(driver_code),
                    "driver_name": str(driver_name),
                    "team_name": str(team_name),
                    "grid_position": self._safe_int(row.get("GridPosition"), fallback=20),
                    "finish_position": self._safe_int(
                        row.get("Position"),
                        fallback=self._safe_int(row.get("ClassifiedPosition"), fallback=20),
                    ),
                    "status": str(row.get("Status", "")),
                }
            )
        return pd.DataFrame.from_records(records)

    def _extract_quali_results_fastf1(self, qualifying_session: Any | None) -> pd.DataFrame:
        if qualifying_session is None:
            return pd.DataFrame()

        results = getattr(qualifying_session, "results", pd.DataFrame())
        if results is None or results.empty:
            return pd.DataFrame()

        records: list[dict[str, Any]] = []
        for _, row in results.iterrows():
            driver_code = self._coalesce(
                row.get("Abbreviation"),
                row.get("DriverNumber"),
                row.get("BroadcastName"),
                default="UNK",
            )
            driver_name = self._coalesce(
                row.get("FullName"),
                f"{row.get('FirstName', '')} {row.get('LastName', '')}".strip(),
                row.get("BroadcastName"),
                default=str(driver_code),
            )
            team_name = self._coalesce(row.get("TeamName"), row.get("TeamId"), default="Unknown")
            best_lap = row.get("Q3")
            if pd.isna(best_lap):
                best_lap = row.get("Q2")
            if pd.isna(best_lap):
                best_lap = row.get("Q1")

            records.append(
                {
                    "driver_code": str(driver_code),
                    "driver_name": str(driver_name),
                    "team_name": str(team_name),
                    "grid_position": self._safe_int(row.get("Position"), fallback=20),
                    "quali_time_seconds": self._timedelta_to_seconds(best_lap),
                }
            )

        frame = pd.DataFrame.from_records(records)
        if frame.empty:
            return frame

        frame["quali_time_seconds"] = pd.to_numeric(frame["quali_time_seconds"], errors="coerce")
        return frame

    def _extract_testing_pace(self, season: int) -> pd.DataFrame:
        cache_key = f"dataset:testing-pace:{season}"
        return self.cache.get_or_set(
            key=cache_key,
            ttl_seconds=60 * 60 * 24,
            loader=lambda: self._extract_testing_pace_uncached(season),
        )

    def _extract_testing_pace_uncached(self, season: int) -> pd.DataFrame:
        try:
            testing_session = self.fastf1_provider.get_testing_session(season)
        except DataIngestionError:
            return pd.DataFrame(columns=["driver_code", "average_speed_kph"])

        laps = getattr(testing_session, "laps", pd.DataFrame())
        if laps is None or laps.empty or "Driver" not in laps.columns:
            return pd.DataFrame(columns=["driver_code", "average_speed_kph"])

        records: list[dict[str, Any]] = []
        grouped = laps.groupby("Driver")
        for driver_code, group in grouped:
            speed_series = group.get("SpeedST", pd.Series(dtype=float)).dropna()
            if speed_series.empty:
                speed_series = group.get("SpeedI1", pd.Series(dtype=float)).dropna()
            average_speed = float(speed_series.mean()) if not speed_series.empty else np.nan
            records.append({"driver_code": str(driver_code), "average_speed_kph": average_speed})
        return pd.DataFrame.from_records(records)

    def _fallback_roster_for_prediction(self, season: int) -> pd.DataFrame:
        historical = self.build_training_dataset(
            self.settings.training_start_year,
            max(self.settings.training_start_year, season - 1),
        )
        if historical.empty:
            return pd.DataFrame()

        latest = (
            historical.sort_values(["season", "round_number"])
            .groupby("driver_code", as_index=False)
            .tail(1)
            .copy()
        )
        latest = latest.sort_values("form_index", ascending=False).reset_index(drop=True)
        latest["grid_position"] = np.arange(1, latest.shape[0] + 1)
        latest["quali_time_seconds"] = latest["grid_position"] * 0.24 + 80.0

        columns = [
            "driver_code",
            "driver_name",
            "team_name",
            "grid_position",
            "quali_time_seconds",
            "dominant_compound",
        ]
        for column in columns:
            if column not in latest.columns:
                latest[column] = "UNKNOWN" if column.endswith("name") else np.nan
        return latest[columns]

    @staticmethod
    def _find_event_row(schedule: pd.DataFrame, round_number: int) -> pd.Series:
        if schedule is None or schedule.empty:
            return pd.Series({"EventName": f"Round {round_number}", "Location": ""})

        round_col = pd.to_numeric(schedule.get("RoundNumber"), errors="coerce").fillna(0).astype(int)
        matches = schedule.loc[round_col == round_number]
        if matches.empty:
            return pd.Series({"EventName": f"Round {round_number}", "Location": ""})
        return matches.iloc[0]

    @staticmethod
    def _select_event_date_column(schedule: pd.DataFrame) -> str | None:
        candidates = [
            "EventDate",
            "EventDateUtc",
            "Session5Date",
            "Session5DateUtc",
            "RaceDate",
            "RaceDateUtc",
        ]
        for column in candidates:
            if column in schedule.columns:
                return column
        return None

    @staticmethod
    def _filter_completed_events(schedule: pd.DataFrame) -> pd.DataFrame:
        if schedule is None or schedule.empty:
            return pd.DataFrame()

        filtered = schedule.copy()
        round_col = pd.to_numeric(filtered.get("RoundNumber"), errors="coerce").fillna(0).astype(int)
        filtered = filtered.loc[round_col > 0]
        if filtered.empty:
            return filtered

        date_column = RaceRepository._select_event_date_column(filtered)
        if date_column is None:
            return filtered

        event_dates = pd.to_datetime(filtered[date_column], errors="coerce", utc=True)
        now_utc = datetime.now(timezone.utc)
        mask = event_dates.isna() | (event_dates <= now_utc)
        return filtered.loc[mask]

    @staticmethod
    def _event_is_completed(event_row: pd.Series, schedule: pd.DataFrame) -> bool:
        event_date = RaceRepository._event_session_datetime(
            event_row=event_row,
            session_keywords=("race",),
        )
        if pd.isna(event_date):
            date_column = RaceRepository._select_event_date_column(schedule)
            if date_column is None:
                return True
            event_date = pd.to_datetime(event_row.get(date_column), errors="coerce", utc=True)
        if pd.isna(event_date):
            return True

        return bool(event_date <= datetime.now(timezone.utc))

    @staticmethod
    def _qualifying_is_available(event_row: pd.Series, schedule: pd.DataFrame) -> bool:
        qualifying_date = RaceRepository._event_session_datetime(
            event_row=event_row,
            session_keywords=("qualifying", "shootout"),
        )
        if pd.isna(qualifying_date):
            date_column = RaceRepository._select_event_date_column(schedule)
            if date_column is None:
                return True
            event_date = pd.to_datetime(event_row.get(date_column), errors="coerce", utc=True)
            if pd.isna(event_date):
                return True
            qualifying_date = event_date - pd.Timedelta(days=1)

        return bool(qualifying_date <= datetime.now(timezone.utc))

    @staticmethod
    def _event_session_datetime(
        event_row: pd.Series,
        session_keywords: tuple[str, ...],
    ) -> pd.Timestamp:
        lowered_keywords = tuple(keyword.lower() for keyword in session_keywords)
        for index in range(1, 6):
            session_name = str(event_row.get(f"Session{index}", "")).strip().lower()
            if not session_name:
                continue
            if not any(keyword in session_name for keyword in lowered_keywords):
                continue

            for suffix in ("DateUtc", "Date"):
                column = f"Session{index}{suffix}"
                if column not in event_row.index:
                    continue
                value = pd.to_datetime(event_row.get(column), errors="coerce", utc=True)
                if not pd.isna(value):
                    return value

        return pd.NaT

    @staticmethod
    def _safe_int(value: Any, fallback: int) -> int:
        try:
            if value is None or (isinstance(value, float) and np.isnan(value)):
                return fallback
            return int(float(value))
        except (TypeError, ValueError):
            return fallback

    @staticmethod
    def _timedelta_to_seconds(value: Any) -> float:
        if value is None:
            return np.nan

        if hasattr(value, "total_seconds"):
            try:
                return float(value.total_seconds())
            except Exception:
                return np.nan

        text = str(value)
        if not text or text.lower() == "nat":
            return np.nan

        if ":" not in text:
            try:
                return float(text)
            except ValueError:
                return np.nan

        minute_part, second_part = text.split(":", maxsplit=1)
        try:
            return float(minute_part) * 60.0 + float(second_part)
        except ValueError:
            return np.nan

    @staticmethod
    def _coalesce(*values: Any, default: str) -> str:
        for value in values:
            text = str(value).strip()
            if text and text.lower() not in {"nan", "nat", "none"}:
                return text
        return default
