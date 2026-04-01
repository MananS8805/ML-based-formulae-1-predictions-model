from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBRegressor

from app.core.config import Settings
from app.core.exceptions import ModelNotTrainedError
from app.domain.interfaces.model_repository import RaceModelRepository
from app.infrastructure.ml.feature_builder import CATEGORICAL_FEATURES, MODEL_FEATURES, NUMERIC_FEATURES


class XGBoostPositionModel(RaceModelRepository):
    GRID_WEIGHT = 0.375

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.pipeline: Pipeline | None = None
        self.residual_std: float = 1.5

    def _build_pipeline(self) -> Pipeline:
        numeric_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
            ]
        )
        categorical_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("onehot", OneHotEncoder(handle_unknown="ignore")),
            ]
        )
        preprocessor = ColumnTransformer(
            transformers=[
                ("num", numeric_pipeline, NUMERIC_FEATURES),
                ("cat", categorical_pipeline, CATEGORICAL_FEATURES),
            ]
        )
        model = XGBRegressor(
            objective="reg:squarederror",
            n_estimators=450,
            learning_rate=0.045,
            max_depth=5,
            subsample=0.85,
            colsample_bytree=0.85,
            reg_lambda=1.0,
            random_state=42,
        )
        return Pipeline(steps=[("preprocessor", preprocessor), ("model", model)])

    def train(self, dataset: pd.DataFrame) -> None:
        if dataset.empty:
            raise ValueError("Training dataset is empty")

        self.pipeline = self._build_pipeline()
        x_train = dataset[MODEL_FEATURES]
        y_train = pd.to_numeric(dataset["finish_position"], errors="coerce").fillna(20.0)

        self.pipeline.fit(x_train, y_train)
        train_pred = self.pipeline.predict(x_train)
        self.residual_std = float(max(np.std(y_train - train_pred), 0.75))

    def predict_expected_positions(self, features: pd.DataFrame) -> pd.Series:
        if self.pipeline is None and not self.load():
            raise ModelNotTrainedError("No trained model available")

        if self.pipeline is None:
            raise ModelNotTrainedError("Model pipeline is not initialized")

        model_pred = pd.Series(self.pipeline.predict(features[MODEL_FEATURES]), index=features.index)
        grid_component = pd.to_numeric(features["grid_position"], errors="coerce").fillna(model_pred)

        # Required weighting: grid position contributes 37.5% to final expected finish.
        blended_pred = self.GRID_WEIGHT * grid_component + (1.0 - self.GRID_WEIGHT) * model_pred
        return blended_pred.clip(lower=1.0)

    def is_trained(self) -> bool:
        return self.pipeline is not None

    def save(self) -> None:
        if self.pipeline is None:
            raise ModelNotTrainedError("Model is not trained")

        payload = {
            "pipeline": self.pipeline,
            "residual_std": self.residual_std,
            "feature_columns": MODEL_FEATURES,
            "grid_weight": self.GRID_WEIGHT,
        }
        artifact_path = Path(self.settings.model_artifact_path)
        artifact_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(payload, artifact_path)

    def load(self) -> bool:
        artifact_path = Path(self.settings.model_artifact_path)
        if not artifact_path.exists():
            return False

        payload = joblib.load(artifact_path)
        self.pipeline = payload.get("pipeline")
        self.residual_std = float(payload.get("residual_std", 1.5))
        return self.pipeline is not None
