"""
YOLOv8 CCTV drainage blockage detection & occlusion estimation endpoints.
"""

import os
from typing import Annotated

import cv2
import numpy as np
import pandas as pd
from fastapi import APIRouter, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse

from api.config import settings
from api.dependencies import get_yolo_model
from api.schemas.api_models import (
    BlockageDetectResponse,
    BoundingBoxDetection,
    SampleImageInfo,
    SampleImagesResponse,
)
from src.floodsentinel.estimate_occlusion import detect_blockage

router = APIRouter(tags=["CCTV Blockage Detection"])

OCCLUSION_CSV = os.path.join(
    settings.base_dir, "runs", "detect", "occlusion_results.csv"
)


def _safe_sample_path(image_name: str) -> str:
    """Resolve a sample CCTV image path safely, preventing directory traversal."""
    clean_name = os.path.basename(image_name)
    if clean_name != image_name or not clean_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid sample image name.",
        )
    sample_dir = os.path.abspath(settings.sample_images_dir)
    full_path = os.path.abspath(os.path.join(sample_dir, clean_name))
    if not full_path.startswith(sample_dir) or not os.path.isfile(full_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sample image '{clean_name}' not found.",
        )
    return full_path


def _to_response(filename: str, raw: dict) -> BlockageDetectResponse:
    detections = [
        BoundingBoxDetection(
            class_id=d["class_id"],
            class_name=d["class_name"],
            confidence=d["confidence"],
            bbox=d["bbox"],
        )
        for d in raw.get("detections", [])
    ]
    return BlockageDetectResponse(
        filename=filename,
        image_width=raw["image_width"],
        image_height=raw["image_height"],
        occlusion_percentage=raw["occlusion_percentage"],
        blockage_score=raw["blockage_score"],
        severity=raw["severity"],
        grate_box=raw.get("grate_box"),
        detections=detections,
        annotated_image_base64=raw.get("annotated_image_base64"),
    )


@router.post(
    "/blockage/detect",
    response_model=BlockageDetectResponse,
    summary="Detect storm drain blockages from an uploaded CCTV image",
    description=(
        "Runs YOLOv8 object detection on an uploaded drain image, calculates grate occlusion percentage "
        "from 'Sewage blockage' vs total grate bounding area, and returns detections plus annotated preview."
    ),
)
async def detect_uploaded_blockage(
    file: Annotated[
        UploadFile, File(description="CCTV drain image file (JPEG/PNG/WEBP)")
    ],
    conf: float = Query(
        0.25, ge=0.05, le=0.95, description="YOLO detection confidence threshold"
    ),
) -> BlockageDetectResponse:
    contents = await file.read()
    if not contents:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Uploaded file is empty.",
        )

    np_arr = np.frombuffer(contents, dtype=np.uint8)
    img_bgr = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if img_bgr is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Could not decode uploaded image. Provide a valid JPEG or PNG file.",
        )

    model = get_yolo_model()
    raw = detect_blockage(img_bgr, model=model, conf=conf, include_annotated_image=True)
    return _to_response(file.filename or "uploaded_image.jpg", raw)


@router.get(
    "/blockage/samples",
    response_model=SampleImagesResponse,
    summary="List available sample CCTV test images",
    description="Returns sample storm drain CCTV images from the test set for interactive YOLOv8 inspection.",
)
def list_sample_images(limit: int = Query(18, ge=1, le=100)) -> SampleImagesResponse:
    samples: list[SampleImageInfo] = []
    seen = set()

    if os.path.exists(OCCLUSION_CSV):
        df = pd.read_csv(OCCLUSION_CSV)
        # Prioritize a diverse mix: highest occlusion first, then medium and low
        high = df.sort_values("occlusion_percentage", ascending=False).head(6)
        rest = df.head(limit)
        combined = pd.concat([high, rest], ignore_index=True)
        for _, row in combined.iterrows():
            name = str(row["image_name"])
            if name in seen:
                continue
            full_path = os.path.join(settings.sample_images_dir, name)
            if os.path.isfile(full_path):
                seen.add(name)
                samples.append(
                    SampleImageInfo(
                        image_name=name,
                        occlusion_percentage=round(
                            float(row["occlusion_percentage"]), 2
                        ),
                        severity=str(row.get("severity", "Low")),
                        image_url=f"{settings.api_prefix}/blockage/sample-image/{name}",
                    )
                )
            if len(samples) >= limit:
                break

    if not samples and os.path.isdir(settings.sample_images_dir):
        for fname in sorted(os.listdir(settings.sample_images_dir))[:limit]:
            if fname.lower().endswith((".jpg", ".jpeg", ".png")):
                samples.append(
                    SampleImageInfo(
                        image_name=fname,
                        occlusion_percentage=0.0,
                        severity="Unknown",
                        image_url=f"{settings.api_prefix}/blockage/sample-image/{fname}",
                    )
                )

    return SampleImagesResponse(total=len(samples), samples=samples)


@router.post(
    "/blockage/detect-sample",
    response_model=BlockageDetectResponse,
    summary="Run live YOLOv8 blockage detection on a sample test CCTV image",
)
def detect_sample_blockage(
    image_name: str = Query(..., description="Sample test image filename"),
    conf: float = Query(0.25, ge=0.05, le=0.95),
) -> BlockageDetectResponse:
    full_path = _safe_sample_path(image_name)
    model = get_yolo_model()
    raw = detect_blockage(
        full_path, model=model, conf=conf, include_annotated_image=True
    )
    return _to_response(os.path.basename(full_path), raw)


@router.get(
    "/blockage/sample-image/{image_name}",
    summary="Fetch a sample CCTV test image",
)
def get_sample_image(image_name: str):
    full_path = _safe_sample_path(image_name)
    return FileResponse(full_path, media_type="image/jpeg")
