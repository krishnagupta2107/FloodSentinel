"""
Meteorological rainfall prediction endpoints.
"""

from fastapi import APIRouter, HTTPException, status

from api.dependencies import get_rainfall_predictor
from api.schemas.api_models import (
    RainfallPredictRequest,
    RainfallPredictResponse,
    SubdivisionsResponse,
)

router = APIRouter(tags=["Rainfall Forecasting"])


@router.get(
    "/risk/subdivisions",
    response_model=SubdivisionsResponse,
    summary="List supported meteorological subdivisions",
    description="Returns the exact list of meteorological subdivision names supported by the XGBoost + LSTM rainfall models.",
)
def list_subdivisions() -> SubdivisionsResponse:
    predictor = get_rainfall_predictor()
    classes = sorted(str(c) for c in predictor.xgb_subdivision_encoder.classes_)
    return SubdivisionsResponse(total=len(classes), subdivisions=classes)


@router.post(
    "/risk/predict",
    response_model=RainfallPredictResponse,
    summary="Predict next-month rainfall using XGBoost + LSTM ensemble",
    description=(
        "Forecasts next-month rainfall volume (in millimeters) based on a 12-month historical rainfall sequence, "
        "meteorological subdivision, and target calendar month. Uses real XGBoost and subdivision-aware LSTM models."
    ),
)
def predict_rainfall(request: RainfallPredictRequest) -> RainfallPredictResponse:
    predictor = get_rainfall_predictor()

    try:
        result = predictor.predict(
            previous_12_months=request.rainfall_lags,
            subdivision=request.subdivision,
            target_month=request.target_month,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(e),
        )
    except Exception:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to execute rainfall forecasting model.",
        )

    return RainfallPredictResponse(
        subdivision=result["subdivision"],
        target_month=result["target_month"],
        xgboost_prediction_mm=result["xgboost_prediction_mm"],
        lstm_prediction_mm=result["lstm_prediction_mm"],
        average_prediction_mm=result["average_prediction_mm"],
    )
