"""
Dependency management and singleton ML model instances for FastAPI.
Optimized for low-memory container environments (Render/Railway 512MB RAM).
"""

import logging
import os
from typing import Any

from api.config import settings

logger = logging.getLogger("floodsentinel.api")

# Singleton cache
_rainfall_predictor: Any | None = None
_overflow_predictor: Any | None = None
_rainfall_normalizer: Any | None = None
_yolo_model: Any | None = None


def get_yolo_model() -> Any:
    """Returns the singleton Ultralytics YOLO model instance for drainage blockage detection."""
    global _yolo_model
    if _yolo_model is None:
        import torch

        torch.set_num_threads(1)
        from ultralytics import YOLO

        model_path = settings.yolo_model_path
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"YOLO model weights not found at: {model_path}")
        logger.info("Initializing YOLOv8 model singleton from %s...", model_path)
        _yolo_model = YOLO(model_path)
    return _yolo_model


def get_rainfall_predictor() -> Any:
    """Returns the singleton instance of RainfallPredictor."""
    global _rainfall_predictor
    if _rainfall_predictor is None:
        logger.info("Initializing RainfallPredictor singleton...")
        from src.floodsentinel.models.rainfall_predictor import RainfallPredictor

        _rainfall_predictor = RainfallPredictor()
    return _rainfall_predictor


def get_overflow_predictor() -> Any:
    """Returns the singleton instance of OverflowPredictor."""
    global _overflow_predictor
    if _overflow_predictor is None:
        logger.info("Initializing OverflowPredictor singleton...")
        from src.floodsentinel.risk.overflow_predictor import OverflowPredictor

        _overflow_predictor = OverflowPredictor()
    return _overflow_predictor


def get_rainfall_normalizer() -> Any:
    """Returns the singleton instance of RainfallNormalizer."""
    global _rainfall_normalizer
    if _rainfall_normalizer is None:
        logger.info("Initializing RainfallNormalizer singleton...")
        from src.floodsentinel.risk.rainfall_normalizer import RainfallNormalizer

        _rainfall_normalizer = RainfallNormalizer()
    return _rainfall_normalizer


def get_fusion_engine(weights: Any | None = None) -> Any:
    """Returns a RiskFusionEngine instance with injected predictors."""
    from src.floodsentinel.risk.risk_fusion import RiskFusionEngine
    from src.floodsentinel.risk.schemas import FusionWeights

    overflow_pred = get_overflow_predictor()
    rain_norm = get_rainfall_normalizer()
    return RiskFusionEngine(
        weights=weights or FusionWeights(),
        rainfall_normalizer=rain_norm,
        overflow_predictor=overflow_pred,
    )


def check_models_health() -> dict[str, bool]:
    """Checks the readiness of all core ML model artifacts on disk without loading into RAM."""
    from src.floodsentinel.models.rainfall_predictor import (
        LSTM_MODEL_PATH,
        XGB_MODEL_PATH,
    )
    from src.floodsentinel.risk.overflow_predictor import (
        DEFAULT_15M_MODEL_PATH,
        DEFAULT_30M_MODEL_PATH,
    )

    yolo_ready = os.path.exists(settings.yolo_model_path)
    rainfall_ready = os.path.exists(XGB_MODEL_PATH) and os.path.exists(LSTM_MODEL_PATH)
    overflow_ready = os.path.exists(DEFAULT_15M_MODEL_PATH) and os.path.exists(
        DEFAULT_30M_MODEL_PATH
    )

    return {
        "blockage": yolo_ready,
        "rainfall": rainfall_ready,
        "overflow": overflow_ready,
        "fusion": overflow_ready and rainfall_ready,
    }
