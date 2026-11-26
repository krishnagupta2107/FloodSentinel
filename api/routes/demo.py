"""
Demonstration endpoint illustrating multi-modal risk fusion.
Clearly labelled as synthetic demonstration data.
"""

import os

import pandas as pd
from fastapi import APIRouter

from api.config import settings
from api.dependencies import (
    get_fusion_engine,
    get_overflow_predictor,
    get_rainfall_predictor,
)
from api.schemas.api_models import DemoRiskResponse, SiteRankOutput
from src.floodsentinel.risk.risk_ranker import rank_sites
from src.floodsentinel.risk.schemas import SiteInput

router = APIRouter(tags=["Demonstration"])

OCCLUSION_CSV = os.path.join(
    settings.base_dir, "runs", "detect", "occlusion_results.csv"
)


def _select_balanced_demo_images() -> list:
    """Selects 10 representative CCTV occlusion records spanning High, Medium, and Low severity."""
    if not os.path.exists(OCCLUSION_CSV):
        return [
            {"image_name": "demo_critical.jpg", "occlusion_percentage": 83.28},
            {"image_name": "demo_high_1.jpg", "occlusion_percentage": 61.56},
            {"image_name": "demo_high_2.jpg", "occlusion_percentage": 54.81},
            {"image_name": "demo_med_1.jpg", "occlusion_percentage": 40.53},
            {"image_name": "demo_med_2.jpg", "occlusion_percentage": 38.06},
            {"image_name": "demo_med_3.jpg", "occlusion_percentage": 31.71},
            {"image_name": "demo_med_4.jpg", "occlusion_percentage": 25.99},
            {"image_name": "demo_low_1.jpg", "occlusion_percentage": 17.75},
            {"image_name": "demo_low_2.jpg", "occlusion_percentage": 6.99},
            {"image_name": "demo_low_3.jpg", "occlusion_percentage": 0.0},
        ]

    df = pd.read_csv(OCCLUSION_CSV)
    high = (
        df[df["occlusion_percentage"] >= 50.0]
        .sort_values("occlusion_percentage", ascending=False)
        .head(3)
    )
    med = df[
        (df["occlusion_percentage"] >= 25.0) & (df["occlusion_percentage"] < 50.0)
    ].head(4)
    low = df[df["occlusion_percentage"] < 25.0].head(3)
    selected = pd.concat([high, med, low], ignore_index=True)
    if len(selected) < 10:
        extra = df[~df["image_name"].isin(selected["image_name"])].head(
            10 - len(selected)
        )
        selected = pd.concat([selected, extra], ignore_index=True)
    return selected.head(10).to_dict(orient="records")


@router.get(
    "/demo/risk",
    response_model=DemoRiskResponse,
    summary="Get sample ranked risk prioritization for 10 demonstration catch basins",
    description=(
        "Executes multi-modal risk fusion on sample CCTV test images paired with synthetic sensor telemetry scenarios. "
        "Explicitly marked as demonstration data."
    ),
)
def get_demo_risk() -> DemoRiskResponse:
    overflow_pred = get_overflow_predictor()
    rainfall_pred = get_rainfall_predictor()
    engine = get_fusion_engine()

    sample_images = _select_balanced_demo_images()

    sample_rainfall_lookback = [
        12.0,
        18.5,
        45.0,
        120.0,
        310.0,
        480.0,
        520.0,
        450.0,
        280.0,
        110.0,
        35.0,
        15.0,
    ]
    subdivision = "ANDAMAN & NICOBAR ISLANDS"
    rain_result = rainfall_pred.predict(
        previous_12_months=sample_rainfall_lookback,
        subdivision=subdivision,
        target_month=6,
    )
    predicted_rain_mm = rain_result["average_prediction_mm"]

    # Diverse synthetic telemetry scenarios spanning CRITICAL, HIGH, MEDIUM, and LOW surcharge conditions
    telemetry_scenarios = [
        {
            "water_level_cm": 225.0,
            "rise_rate_cm_per_15min": 24.0,
            "rainfall_mm_per_hr": 85.0,
            "cumulative_rain_6hr_mm": 210.0,
            "cumulative_rain_24hr_mm": 360.0,
            "pipe_diameter_mm": 400.0,
            "pipe_slope": 0.005,
            "elevation_m": 2.0,
            "month": 6,
            "pipe_material": "Concrete",
        },
        {
            "water_level_cm": 185.0,
            "rise_rate_cm_per_15min": 18.0,
            "rainfall_mm_per_hr": 65.0,
            "cumulative_rain_6hr_mm": 150.0,
            "cumulative_rain_24hr_mm": 260.0,
            "pipe_diameter_mm": 450.0,
            "pipe_slope": 0.008,
            "elevation_m": 5.0,
            "month": 6,
            "pipe_material": "Cast Iron",
        },
        {
            "water_level_cm": 145.0,
            "rise_rate_cm_per_15min": 14.0,
            "rainfall_mm_per_hr": 45.0,
            "cumulative_rain_6hr_mm": 110.0,
            "cumulative_rain_24hr_mm": 190.0,
            "pipe_diameter_mm": 600.0,
            "pipe_slope": 0.012,
            "elevation_m": 9.0,
            "month": 6,
            "pipe_material": "Concrete",
        },
        {
            "water_level_cm": 92.0,
            "rise_rate_cm_per_15min": 8.5,
            "rainfall_mm_per_hr": 35.0,
            "cumulative_rain_6hr_mm": 70.0,
            "cumulative_rain_24hr_mm": 150.0,
            "pipe_diameter_mm": 600.0,
            "pipe_slope": 0.015,
            "elevation_m": 12.0,
            "month": 6,
            "pipe_material": "Concrete",
        },
        {
            "water_level_cm": 50.0,
            "rise_rate_cm_per_15min": 2.0,
            "rainfall_mm_per_hr": 10.0,
            "cumulative_rain_6hr_mm": 20.0,
            "cumulative_rain_24hr_mm": 40.0,
            "pipe_diameter_mm": 600.0,
            "pipe_slope": 0.01,
            "elevation_m": 18.0,
            "month": 6,
            "pipe_material": "PVC",
        },
        {
            "water_level_cm": 20.0,
            "rise_rate_cm_per_15min": 0.0,
            "rainfall_mm_per_hr": 0.0,
            "cumulative_rain_6hr_mm": 0.0,
            "cumulative_rain_24hr_mm": 0.0,
            "pipe_diameter_mm": 600.0,
            "pipe_slope": 0.02,
            "elevation_m": 22.0,
            "month": 6,
            "pipe_material": "Concrete",
        },
    ]

    site_inputs = []
    for idx, row in enumerate(sample_images):
        site_id = f"SITE_CATCH_{idx+1:03d}"
        tel = telemetry_scenarios[
            min(
                idx // 2 if idx < 4 else (idx - 1) % len(telemetry_scenarios),
                len(telemetry_scenarios) - 1,
            )
        ]
        if idx == 0:
            tel = telemetry_scenarios[0]
        elif idx == 1:
            tel = telemetry_scenarios[1]
        elif idx in (2, 3):
            tel = telemetry_scenarios[2]
        elif idx in (4, 5):
            tel = telemetry_scenarios[3]
        elif idx in (6, 7):
            tel = telemetry_scenarios[4]
        else:
            tel = telemetry_scenarios[5]

        p15, p30 = overflow_pred.predict_proba(tel)
        # Ensure representative rainfall spread across catchments (monsoon peak to light drizzle)
        rain_multipliers = [4.8, 3.2, 2.2, 1.8, 1.5, 1.2, 1.0, 0.7, 0.4, 0.2]
        site_rain = round(
            predicted_rain_mm * rain_multipliers[idx % len(rain_multipliers)], 1
        )

        site_inputs.append(
            SiteInput(
                site_id=site_id,
                image_name=row.get("image_name"),
                occlusion_percentage=float(row.get("occlusion_percentage", 0.0)),
                overflow_probability_15min=p15,
                overflow_probability_30min=p30,
                rainfall_prediction_mm=max(0.0, site_rain),
                vulnerability_score=None,
                metadata={"subdivision": subdivision, "telemetry": tel},
            )
        )

    ranked_results = rank_sites(site_inputs, engine=engine)

    outputs = [
        SiteRankOutput(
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
        for r in ranked_results
    ]

    notice_text = (
        "DEMO DATA NOTICE: The underlying ML models (YOLO, XGBoost, LSTM) are real and fully trained. "
        "However, the catch basin site IDs and sensor-to-camera bindings in this demonstration are synthetic scenarios. "
        "Production usage requires mapping real IoT telemetry streams to specific municipal GIS sites."
    )

    return DemoRiskResponse(
        is_demo_data=True,
        notice=notice_text,
        demo_warning=notice_text,
        total_sites=len(outputs),
        ranked_sites=outputs,
    )
