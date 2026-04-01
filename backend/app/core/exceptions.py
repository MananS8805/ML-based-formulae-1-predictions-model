from __future__ import annotations


class DataIngestionError(RuntimeError):
    """Raised when upstream motorsport data cannot be loaded."""


class ModelNotTrainedError(RuntimeError):
    """Raised when inference is requested before a model is trained."""


class PredictionError(RuntimeError):
    """Raised when race predictions cannot be produced."""
