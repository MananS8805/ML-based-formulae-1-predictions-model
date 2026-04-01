from __future__ import annotations

from typing import Protocol

import pandas as pd


class RaceModelRepository(Protocol):
    residual_std: float

    def train(self, dataset: pd.DataFrame) -> None:
        ...

    def is_trained(self) -> bool:
        ...

    def predict_expected_positions(self, features: pd.DataFrame) -> pd.Series:
        ...

    def save(self) -> None:
        ...

    def load(self) -> bool:
        ...
