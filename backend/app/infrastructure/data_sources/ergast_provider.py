from __future__ import annotations

from datetime import timedelta
from typing import Any

import pandas as pd
import requests
import requests_cache

from app.core.config import Settings
from app.core.exceptions import DataIngestionError
from app.infrastructure.cache.cache_manager import PersistentTTLCache


class ErgastProvider:
    """Ergast HTTP adapter with persistent response caching."""

    def __init__(self, settings: Settings, cache: PersistentTTLCache[Any]) -> None:
        self.settings = settings
        self.cache = cache
        self.http = requests_cache.CachedSession(
            cache_name=str(settings.ergast_cache_path),
            backend="sqlite",
            expire_after=timedelta(hours=12),
            allowable_methods=("GET",),
        )

    def _fetch_json(self, endpoint: str) -> dict[str, Any]:
        key = f"ergast:{endpoint}"

        def _loader() -> dict[str, Any]:
            url = f"{self.settings.ergast_base_url}/{endpoint}.json"
            try:
                response = self.http.get(url, timeout=self.settings.request_timeout_seconds)
                response.raise_for_status()
                return response.json()
            except requests.RequestException as exc:
                raise DataIngestionError(f"Ergast request failed for {url}") from exc

        return self.cache.get_or_set(key=key, ttl_seconds=60 * 60 * 12, loader=_loader)

    def get_race_results(self, season: int, round_number: int) -> pd.DataFrame:
        payload = self._fetch_json(f"{season}/{round_number}/results")
        races = payload.get("MRData", {}).get("RaceTable", {}).get("Races", [])
        if not races:
            return pd.DataFrame()

        rows = races[0].get("Results", [])
        records = []
        for row in rows:
            driver = row.get("Driver", {})
            constructor = row.get("Constructor", {})
            records.append(
                {
                    "driver_code": driver.get("code") or driver.get("driverId", "UNK").upper()[:3],
                    "driver_name": f"{driver.get('givenName', '')} {driver.get('familyName', '')}".strip(),
                    "team_name": constructor.get("name", "Unknown"),
                    "grid_position": int(row.get("grid", 20) or 20),
                    "finish_position": int(row.get("position", 20) or 20),
                    "status": row.get("status", ""),
                }
            )
        return pd.DataFrame.from_records(records)

    def get_qualifying_results(self, season: int, round_number: int) -> pd.DataFrame:
        payload = self._fetch_json(f"{season}/{round_number}/qualifying")
        races = payload.get("MRData", {}).get("RaceTable", {}).get("Races", [])
        if not races:
            return pd.DataFrame()

        rows = races[0].get("QualifyingResults", [])
        records = []
        for row in rows:
            driver = row.get("Driver", {})
            constructor = row.get("Constructor", {})
            best_time = row.get("Q3") or row.get("Q2") or row.get("Q1") or "0:00.000"
            records.append(
                {
                    "driver_code": driver.get("code") or driver.get("driverId", "UNK").upper()[:3],
                    "driver_name": f"{driver.get('givenName', '')} {driver.get('familyName', '')}".strip(),
                    "team_name": constructor.get("name", "Unknown"),
                    "grid_position": int(row.get("position", 20) or 20),
                    "quali_time_str": best_time,
                }
            )

        frame = pd.DataFrame.from_records(records)
        if frame.empty:
            return frame

        frame["quali_time_seconds"] = frame["quali_time_str"].apply(self._lap_time_to_seconds)
        return frame

    @staticmethod
    def _lap_time_to_seconds(time_str: str) -> float:
        if not time_str:
            return 0.0
        parts = time_str.split(":")
        if len(parts) == 1:
            return float(parts[0])
        minutes, seconds = parts
        return float(minutes) * 60.0 + float(seconds)
