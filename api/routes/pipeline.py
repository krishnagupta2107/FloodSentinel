"""
End-to-end multi-modal flood risk assessment pipeline endpoint.
Executes Model 1 (YOLOv8) + Model 2 (Overflow XGBoost) + Model 3 (Rainfall LSTM+XGBoost)
and fuses them into a single calibrated SiteRankOutput.
"""

import json
import os
from typing import Annotated

import cv2
import numpy as np
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from api.dependencies import (
    get_fusion_engine,
    get_overflow_predictor,
    get_rainfall_predictor,
    get_yolo_model,
)
from api.routes.blockage import _safe_sample_path, _to_response
from api.schemas.api_models import (
    BlockageDetectResponse,
    FusionWeightsInput,
    OverflowPredictResponse,
    OverflowTelemetryInput,
    PipelineAssessResponse,
    RainfallPredictRequest,
    RainfallPredictResponse,
    SiteRankOutput,
)
from src.floodsentinel.estimate_occlusion import detect_blockage
from src.floodsentinel.risk.risk_ranker import rank_sites
from src.floodsentinel.risk.schemas import FusionWeights, SiteInput

router = APIRouter(tags=["End-to-End Pipeline"])


@router.post(
    "/pipeline/assess",
    response_model=PipelineAssessResponse,
    summary="Run full end-to-end Model 1 + Model 2 + Model 3 + Risk Fusion pipeline",
    description=(
        "Evaluates a single drainage site end-to-end from raw CCTV image (uploaded or sample), "
        "raw sensor telemetry JSON, and raw 12-month rainfall sequence JSON."
    ),
)
async def assess_pipeline(
    site_id: str = Form("SITE_CUSTOM_001"),
    image_file: Annotated[UploadFile | None, File()] = None,
    sample_image_name: str | None = Form(None),
    occlusion_percentage: float | None = Form(None),
    overflow_json: str | None = Form(None),
    rainfall_json: str | None = Form(None),
    weights_json: str | None = Form(None),
    vulnerability_score: float | None = Form(None),
    conf: float = Form(0.25),
) -> PipelineAssessResponse:
    blockage_resp: BlockageDetectResponse | None = None
    rainfall_resp: RainfallPredictResponse | None = None
    overflow_resp: OverflowPredictResponse | None = None

    occ_pct = occlusion_percentage
    image_name: str | None = sample_image_name

    # 1. Model 1: YOLOv8 Blockage Detection
    if image_file is not None and image_file.filename:
        contents = await image_file.read()
        if not contents:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Uploaded image file is empty.",
            )
        img_bgr = cv2.imdecode(
            np.frombuffer(contents, dtype=np.uint8), cv2.IMREAD_COLOR
        )
        if img_bgr is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Invalid image file uploaded.",
            )
        raw = detect_blockage(
            img_bgr, model=get_yolo_model(), conf=conf, include_annotated_image=True
        )
        image_name = image_file.filename
        blockage_resp = _to_response(image_name, raw)
        occ_pct = blockage_resp.occlusion_percentage
    elif sample_image_name:
        sample_path = _safe_sample_path(sample_image_name)
        raw = detect_blockage(
            sample_path, model=get_yolo_model(), conf=conf, include_annotated_image=True
        )
        image_name = os.path.basename(sample_path)
        blockage_resp = _to_response(image_name, raw)
        occ_pct = blockage_resp.occlusion_percentage

    # 2. Parse weights if provided
    fusion_weights: FusionWeights | None = None
    if weights_json:
        try:
            w_in = FusionWeightsInput(**json.loads(weights_json))
            fusion_weights = FusionWeights(
                blockage_weight=w_in.blockage_weight,
                overflow_weight=w_in.overflow_weight,
                rainfall_weight=w_in.rainfall_weight,
                vulnerability_weight=w_in.vulnerability_weight,
                overflow_15min_weight=w_in.overflow_15min_weight,
                overflow_30min_weight=w_in.overflow_30min_weight,
            )
        except (ValueError, TypeError, json.JSONDecodeError, KeyError) as e:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Invalid weights_json: {e}",
            )

    engine = get_fusion_engine(weights=fusion_weights)

    # 3. Model 2: Overflow Onset Prediction
    p15: float | None = None
    p30: float | None = None
    if overflow_json:
        try:
            tel = OverflowTelemetryInput(**json.loads(overflow_json))
            p15, p30 = get_overflow_predictor().predict_proba(tel.model_dump())
            ov_score = engine.compute_overflow_score(p15, p30)
            overflow_resp = OverflowPredictResponse(
                overflow_probability_15min=round(p15, 4),
                overflow_probability_30min=round(p30, 4),
                overflow_score=round(ov_score, 4),
            )
        except (
            ValueError,
            TypeError,
            json.JSONDecodeError,
            KeyError,
            RuntimeError,
        ) as e:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Invalid overflow_json: {e}",
            )

    # 4. Model 3: Rainfall Forecasting
    rain_mm: float | None = None
    if rainfall_json:
        try:
            rain_req = RainfallPredictRequest(**json.loads(rainfall_json))
            res = get_rainfall_predictor().predict(
                previous_12_months=rain_req.rainfall_lags,
                subdivision=rain_req.subdivision,
                target_month=rain_req.target_month,
            )
            rain_mm = res["average_prediction_mm"]
            rainfall_resp = RainfallPredictResponse(**res)
        except (
            ValueError,
            TypeError,
            json.JSONDecodeError,
            KeyError,
            RuntimeError,
        ) as e:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Invalid rainfall_json: {e}",
            )

    # 5. Risk Fusion
    try:
        ranked = rank_sites(
            [
                SiteInput(
                    site_id=site_id,
                    image_name=image_name,
                    occlusion_percentage=occ_pct,
                    overflow_probability_15min=p15,
                    overflow_probability_30min=p30,
                    rainfall_prediction_mm=rain_mm,
                    vulnerability_score=vulnerability_score,
                )
            ],
            engine=engine,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(e),
        )

    r = ranked[0]
    site_out = SiteRankOutput(
        rank=r.rank,
        site_id=r.site_id,
        risk_score=r.risk_score,
        composite_risk_score=r.risk_score,
        risk_level=r.risk_level.value,
        image_name=r.image_name,
        occlusion_percentage=r.raw_inputs.get("occlusion_percentage"),
        blockage_score=r.blockage_score,
        overflow_probability_15min=r.raw_inputs.get("overflow_probability_15min"),
        overflow_probability_30min=r.raw_inputs.get("overflow_probability_30min"),
        overflow_score=r.overflow_score,
        rainfall_prediction_mm=r.raw_inputs.get("rainfall_prediction_mm"),
        rainfall_score=r.rainfall_score,
        vulnerability_score=r.vulnerability_score,
        vulnerability_available=r.vulnerability_available,
        dominant_risk_factor=r.dominant_risk_factor,
        explanation=r.explanation,
        factor_breakdown=r.factor_breakdown,
    )

    return PipelineAssessResponse(
        site=site_out,
        blockage=blockage_resp,
        rainfall=rainfall_resp,
        overflow=overflow_resp,
    )
