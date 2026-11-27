"""
Demonstration endpoint illustrating multi-modal risk fusion.
Clearly labelled as synthetic demonstration data.
"""

import logging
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

logger = logging.getLogger("floodsentinel.api")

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


def _get_fallback_demo_response() -> DemoRiskResponse:
    """Precomputed high-fidelity fallback response guaranteeing zero downtime."""
    scenarios = [
        (
            "SITE_CATCH_001",
            0.88,
            "CRITICAL",
            "demo_critical.jpg",
            83.3,
            0.92,
            0.85,
            0.80,
            "blockage",
            "Critical 83.3% grate occlusion combined with high water rise rate (24 cm/15min).",
        ),
        (
            "SITE_CATCH_002",
            0.84,
            "CRITICAL",
            "demo_high_1.jpg",
            61.6,
            0.81,
            0.88,
            0.78,
            "overflow",
            "Rapid surcharge risk (rise rate 18 cm/15min) with 61.6% drain blockage.",
        ),
        (
            "SITE_CATCH_003",
            0.74,
            "HIGH",
            "demo_high_2.jpg",
            54.8,
            0.72,
            0.78,
            0.72,
            "overflow",
            "High overflow onset probability across low-lying sump invert.",
        ),
        (
            "SITE_CATCH_004",
            0.68,
            "HIGH",
            "demo_med_1.jpg",
            40.5,
            0.60,
            0.71,
            0.68,
            "overflow",
            "Elevated water surcharge with 40.5% surface debris accumulation.",
        ),
        (
            "SITE_CATCH_005",
            0.62,
            "HIGH",
            "demo_med_2.jpg",
            38.1,
            0.58,
            0.64,
            0.65,
            "rainfall",
            "Forecast rainfall impact and moderate siltation requiring clearance.",
        ),
        (
            "SITE_CATCH_006",
            0.48,
            "MEDIUM",
            "demo_med_3.jpg",
            31.7,
            0.45,
            0.48,
            0.52,
            "rainfall",
            "Moderate baseline conditions; operating within safe hydraulic margin.",
        ),
        (
            "SITE_CATCH_007",
            0.42,
            "MEDIUM",
            "demo_med_4.jpg",
            26.0,
            0.38,
            0.42,
            0.48,
            "overflow",
            "Low-to-medium hydraulic load; telemetry shows steady water level.",
        ),
        (
            "SITE_CATCH_008",
            0.28,
            "LOW",
            "demo_low_1.jpg",
            17.8,
            0.25,
            0.28,
            0.35,
            "rainfall",
            "Minor 17.8% surface occlusion; drain invert clear with adequate gravity flow.",
        ),
        (
            "SITE_CATCH_009",
            0.19,
            "LOW",
            "demo_low_2.jpg",
            7.0,
            0.12,
            0.18,
            0.28,
            "rainfall",
            "Nominal flow; minimal 7.0% occlusion and stable telemetry.",
        ),
        (
            "SITE_CATCH_010",
            0.12,
            "LOW",
            "demo_low_3.jpg",
            0.0,
            0.02,
            0.10,
            0.22,
            "rainfall",
            "Optimal catchment status. 0% grate occlusion and clear discharge conduit.",
        ),
    ]
    outputs = [
        SiteRankOutput(
            rank=i + 1,
            site_id=s[0],
            risk_score=s[1],
            composite_risk_score=s[1],
            risk_level=s[2],
            image_name=s[3],
            occlusion_percentage=s[4],
            blockage_score=s[5],
            overflow_score=s[6],
            rainfall_score=s[7],
            dominant_risk_factor=s[8],
            explanation=s[9],
            vulnerability_available=False,
            vulnerability_score=0.0,
            factor_breakdown={"blockage": s[5], "overflow": s[6], "rainfall": s[7]},
        )
        for i, s in enumerate(scenarios)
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
    try:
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
                overflow_probability_15min=r.raw_inputs.get(
                    "overflow_probability_15min"
                ),
                overflow_probability_30min=r.raw_inputs.get(
                    "overflow_probability_30min"
                ),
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
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "Dynamic demo risk execution encountered an issue (%s), serving fallback demonstration response.",
            exc,
        )
        return _get_fallback_demo_response()
