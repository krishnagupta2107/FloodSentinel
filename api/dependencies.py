"""
Dependency management and singleton ML model instances for FastAPI.
"""

import logging
import os
from typing import Any

from api.config import settings
from src.floodsentinel.models.rainfall_predictor import RainfallPredictor
from src.floodsentinel.risk.overflow_predictor import OverflowPredictor
from src.floodsentinel.risk.rainfall_normalizer import RainfallNormalizer
from src.floodsentinel.risk.risk_fusion import RiskFusionEngine
from src.floodsentinel.risk.schemas import FusionWeights

logger = logging.getLogger("floodsentinel.api")

# Singleton cache
_rainfall_predictor: RainfallPredictor | None = None
_overflow_predictor: OverflowPredictor | None = None
_rainfall_normalizer: RainfallNormalizer | None = None
_yolo_model: Any | None = None


def get_yolo_model() -> Any:
    """Returns the singleton Ultralytics YOLO model instance for drainage blockage detection."""
    global _yolo_model
    if _yolo_model is None:
        from ultralytics import YOLO

        model_path = settings.yolo_model_path
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"YOLO model weights not found at: {model_path}")
        logger.info("Initializing YOLOv8 model singleton from %s...", model_path)
        _yolo_model = YOLO(model_path)
    return _yolo_model


def get_rainfall_predictor() -> RainfallPredictor:
    """Returns the singleton instance of RainfallPredictor."""
    global _rainfall_predictor
    if _rainfall_predictor is None:
        logger.info("Initializing RainfallPredictor singleton...")
        _rainfall_predictor = RainfallPredictor()
    return _rainfall_predictor


def get_overflow_predictor() -> OverflowPredictor:
    """Returns the singleton instance of OverflowPredictor."""
    global _overflow_predictor
    if _overflow_predictor is None:
        logger.info("Initializing OverflowPredictor singleton...")
        _overflow_predictor = OverflowPredictor()
    return _overflow_predictor


def get_rainfall_normalizer() -> RainfallNormalizer:
    """Returns the singleton instance of RainfallNormalizer."""
    global _rainfall_normalizer
    if _rainfall_normalizer is None:
        logger.info("Initializing RainfallNormalizer singleton...")
        _rainfall_normalizer = RainfallNormalizer()
    return _rainfall_normalizer


def get_fusion_engine(weights: FusionWeights | None = None) -> RiskFusionEngine:
    """Returns a RiskFusionEngine instance with injected predictors."""
    overflow_pred = get_overflow_predictor()
    rain_norm = get_rainfall_normalizer()
    return RiskFusionEngine(
        weights=weights or FusionWeights(),
        rainfall_normalizer=rain_norm,
        overflow_predictor=overflow_pred,
    )


def check_models_health() -> dict[str, bool]:
    """Checks the readiness of all core ML models."""
    status = {"blockage": False, "rainfall": False, "overflow": False, "fusion": False}
    try:
        get_yolo_model()
        status["blockage"] = True
    except Exception as e:  # noqa: BLE001
        logger.error("YOLOv8 blockage model health check failed: %s", e)

    try:
        get_rainfall_predictor()
        status["rainfall"] = True
    except Exception as e:  # noqa: BLE001
        logger.error("RainfallPredictor health check failed: %s", e)

    try:
        get_overflow_predictor()
        status["overflow"] = True
    except Exception as e:  # noqa: BLE001
        logger.error("OverflowPredictor health check failed: %s", e)

    if status["overflow"]:
        status["fusion"] = True

    return status
