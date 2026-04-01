from __future__ import annotations

import numpy as np
import pandas as pd

from app.core.circuit_types import DEFAULT_CIRCUIT_TYPE

NUMERIC_FEATURES = [
    "grid_position",
    "form_index",
    "quali_time_seconds",
    "air_temp",
    "track_temp",
    "humidity",
    "wind_speed",
    "rainfall",
    "ers_efficiency",
    "average_speed_kph",
    "round_number",
]

CATEGORICAL_FEATURES = ["dominant_compound", "circuit_type"]

MODEL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


class FeatureBuilder:
    def prepare_training_dataset(self, frame: pd.DataFrame) -> pd.DataFrame:
        df = self._base_cleanup(frame)
        df["ers_efficiency"] = self._simulate_ers_efficiency(df)
        df = self._fill_defaults(df)
        df["finish_position"] = pd.to_numeric(df["finish_position"], errors="coerce").fillna(20.0)
        return df

    def prepare_inference_dataset(self, frame: pd.DataFrame) -> pd.DataFrame:
        df = self._base_cleanup(frame)
        df["ers_efficiency"] = self._simulate_ers_efficiency(df)
        return self._fill_defaults(df)

    def _base_cleanup(self, frame: pd.DataFrame) -> pd.DataFrame:
        df = frame.copy()
        if "circuit_type" not in df.columns:
            df["circuit_type"] = DEFAULT_CIRCUIT_TYPE

        if "dominant_compound" not in df.columns:
            df["dominant_compound"] = "UNKNOWN"

        for column in [
            "grid_position",
            "form_index",
            "quali_time_seconds",
            "air_temp",
            "track_temp",
            "humidity",
            "wind_speed",
            "rainfall",
            "average_speed_kph",
            "round_number",
        ]:
            if column not in df.columns:
                df[column] = np.nan

        return df

    def _fill_defaults(self, frame: pd.DataFrame) -> pd.DataFrame:
        df = frame.copy()
        numeric_defaults = {
            "grid_position": 15.0,
            "form_index": 0.5,
            "quali_time_seconds": np.nan,
            "air_temp": 25.0,
            "track_temp": 35.0,
            "humidity": 50.0,
            "wind_speed": 8.0,
            "rainfall": 0.0,
            "ers_efficiency": 0.5,
            "average_speed_kph": 200.0,
            "round_number": 1.0,
        }

        for column, default_value in numeric_defaults.items():
            df[column] = pd.to_numeric(df[column], errors="coerce")
            if np.isnan(default_value):
                df[column] = df[column].fillna(df[column].median())
            else:
                df[column] = df[column].fillna(default_value)

        df["dominant_compound"] = df["dominant_compound"].fillna("UNKNOWN").astype(str)
        df["circuit_type"] = df["circuit_type"].fillna(DEFAULT_CIRCUIT_TYPE).astype(str)
        return df

    @staticmethod
    def _simulate_ers_efficiency(frame: pd.DataFrame) -> pd.Series:
        df = frame.copy()
        quali = pd.to_numeric(df.get("quali_time_seconds", pd.Series(dtype=float)), errors="coerce")
        speed = pd.to_numeric(df.get("average_speed_kph", pd.Series(dtype=float)), errors="coerce")
        form = pd.to_numeric(df.get("form_index", pd.Series(dtype=float)), errors="coerce").fillna(0.5)

        if quali.notna().any():
            quali_norm = 1.0 - (quali - quali.min()) / max(quali.max() - quali.min(), 1e-6)
        else:
            quali_norm = pd.Series(0.5, index=df.index)

        if speed.notna().any():
            speed_norm = (speed - speed.min()) / max(speed.max() - speed.min(), 1e-6)
        else:
            speed_norm = pd.Series(0.5, index=df.index)

        ers = 0.45 * quali_norm.fillna(0.5) + 0.35 * speed_norm.fillna(0.5) + 0.20 * form.clip(0, 1)
        return ers.clip(0.0, 1.0)
