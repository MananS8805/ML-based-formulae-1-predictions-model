from __future__ import annotations

import numpy as np
import pandas as pd


def add_weighted_form_index(frame: pd.DataFrame) -> pd.DataFrame:
    """Adds a weighted rolling 5-race Form Index where higher is better."""
    if frame.empty:
        frame["form_index"] = []
        return frame

    df = frame.sort_values(["driver_code", "season", "round_number"]).copy()
    df["_performance"] = (21 - df["finish_position"].clip(lower=1, upper=20)).astype(float)

    def _weighted_index(series: pd.Series) -> pd.Series:
        values = series.to_numpy(dtype=float)
        out = np.zeros_like(values)
        for idx in range(values.shape[0]):
            start = max(0, idx - 4)
            window = values[start : idx + 1]
            weights = np.arange(1, window.shape[0] + 1, dtype=float)
            out[idx] = float(np.dot(window, weights) / weights.sum())
        return pd.Series(out, index=series.index)

    df["form_index"] = (
        df.groupby("driver_code", group_keys=False)["_performance"]
        .apply(_weighted_index)
        .fillna(df["_performance"].median())
        / 20.0
    )
    df.drop(columns=["_performance"], inplace=True)
    return df
