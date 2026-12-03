"""
Configuration settings for FloodSentinel FastAPI backend.
"""

import os

from pydantic import BaseModel

_BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../"))


def _resolve_default_yolo_path() -> str:
    env_path = os.getenv("YOLO_MODEL_PATH")
    if env_path:
        return env_path
    candidates = [
        os.path.join(
            _BASE_DIR,
            "runs",
            "detect",
            "flood_sentinels_optimized_m-4",
            "weights",
            "best.pt",
        ),
        os.path.join(
            _BASE_DIR, "runs", "detect", "flood_sentinels_v3", "weights", "best.pt"
        ),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return candidates[0]


def _resolve_sample_images_dir() -> str:
    env_dir = os.getenv("SAMPLE_IMAGES_DIR")
    if env_dir:
        return env_dir
    for sub in ("test", "valid", "train"):
        candidate = os.path.join(_BASE_DIR, "Yolo Dataset", sub, "images")
        if os.path.isdir(candidate):
            return candidate
    return os.path.join(_BASE_DIR, "Yolo Dataset", "test", "images")


class Settings(BaseModel):
    app_name: str = "FloodSentinel API"
    app_version: str = "1.0.0"
    api_prefix: str = "/api"
    host: str = os.getenv("API_HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", os.getenv("API_PORT", "8000")))
    environment: str = os.getenv("ENVIRONMENT", "development")

    # CORS configuration - default to standard frontend development ports
    cors_origins: list[str] = (
        [
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "").split(",")
            if origin.strip()
        ]
        if os.getenv("CORS_ORIGINS")
        else [
            "http://localhost:3000",
            "http://localhost:5173",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:5173",
            "https://flood-sentinel-psi.vercel.app",
        ]
    )

    # Repository paths (relative to base dir)
    base_dir: str = _BASE_DIR
    yolo_model_path: str = _resolve_default_yolo_path()
    sample_images_dir: str = _resolve_sample_images_dir()
    db_path: str = os.getenv(
        "FLOODSENTINEL_DB_PATH",
        os.path.join(_BASE_DIR, "data", "floodsentinel.db"),
    )


settings = Settings()
