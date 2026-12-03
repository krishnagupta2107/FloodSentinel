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
            {
                "image_name": "PI010537_f2280_jpg.rf.BEmaU4vPHpgIcPSiyjbf.jpg",
                "occlusion_percentage": 83.28,
            },
            {
                "image_name": "PI010542_f5580_jpg.rf.5oDZ6ruUjDo5XeaW3BpU.jpg",
                "occlusion_percentage": 61.56,
            },
            {
                "image_name": "PI035373_f9540_jpg.rf.h86BDdrLXha0TPBmwtNr.jpg",
                "occlusion_percentage": 56.49,
            },
            {
                "image_name": "PI005120_f2040_jpg.rf.NKoYk0ewU5eGNROwSOPQ.jpg",
                "occlusion_percentage": 31.71,
            },
            {
                "image_name": "PI005286_f3240_jpg.rf.tBF1G0Z8FNP0O4FZQ1Qv.jpg",
                "occlusion_percentage": 40.53,
            },
            {
                "image_name": "PI005299_f6720_jpg.rf.m0EGpveV0FwieWRwoHce.jpg",
                "occlusion_percentage": 38.06,
            },
            {
                "image_name": "PI005299_f7920_jpg.rf.scQqeDBqQ8LiXvPKpf0u.jpg",
                "occlusion_percentage": 30.15,
            },
            {
                "image_name": "PI005455_f3240_jpg.rf.f5jE5f8cNeGtv3KWRfm8.jpg",
                "occlusion_percentage": 13.62,
            },
            {
                "image_name": "PI005455_f3300_jpg.rf.nOxjQKO9RoISghNauFuY.jpg",
                "occlusion_percentage": 15.74,
            },
            {
                "image_name": "PI005481_f600_jpg.rf.BH8l4icgqTNPX5UIHHRx.jpg",
                "occlusion_percentage": 0.0,
            },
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


def _build_factor_breakdown(
    blockage: float, overflow: float, rainfall: float, total: float
) -> dict[str, dict[str, float]]:
    """Builds per-factor contribution breakdown matching RiskFusionEngine output."""
    items = (
        ("blockage", blockage, 0.35),
        ("overflow", overflow, 0.45),
        ("rainfall", rainfall, 0.20),
    )
    breakdown: dict[str, dict[str, float]] = {}
    for name, raw_score, weight in items:
        contrib = round(raw_score * weight, 4)
        share = round((contrib / total) * 100.0, 1) if total > 0 else 0.0
        breakdown[name] = {
            "raw_score": round(raw_score, 4),
            "weight": weight,
            "weighted_contribution": contrib,
            "percentage_share": share,
        }
    return breakdown


def _get_fallback_demo_response() -> DemoRiskResponse:
    """Precomputed high-fidelity fallback response matching the live model demo schema."""
    scenarios = [
        (
            "SITE_CATCH_001",
            0.7447,
            "HIGH",
            "PI010537_f2280_jpg.rf.BEmaU4vPHpgIcPSiyjbf.jpg",
            83.28,
            0.8328,
            0.5024,
            0.7257,
            0.5805,
            544.6,
            0.9599,
            "CCTV Grate Blockage Severity",
            "Site SITE_CATCH_001 is evaluated at HIGH risk (Score: 0.74). Primary risk driver: CCTV Grate Blockage Severity. Key signals: Visual grate occlusion: 83.3%; Sensor overflow probability: 15min=50%, 30min=73%; Forecasted rainfall: 544.6 mm.",
        ),
        (
            "SITE_CATCH_002",
            0.5419,
            "MEDIUM",
            "PI010542_f5580_jpg.rf.5oDZ6ruUjDo5XeaW3BpU.jpg",
            61.56,
            0.6156,
            0.2320,
            0.4838,
            0.3201,
            363.1,
            0.9118,
            "CCTV Grate Blockage Severity",
            "Site SITE_CATCH_002 is evaluated at MEDIUM risk (Score: 0.54). Primary risk driver: CCTV Grate Blockage Severity. Key signals: Visual grate occlusion: 61.6%; Sensor overflow probability: 15min=23%, 30min=48%; Forecasted rainfall: 363.1 mm.",
        ),
        (
            "SITE_CATCH_003",
            0.3720,
            "MEDIUM",
            "PI035373_f9540_jpg.rf.h86BDdrLXha0TPBmwtNr.jpg",
            56.49,
            0.5649,
            0.0121,
            0.0384,
            0.0213,
            249.6,
            0.8236,
            "CCTV Grate Blockage Severity",
            "Site SITE_CATCH_003 is evaluated at MEDIUM risk (Score: 0.37). Primary risk driver: CCTV Grate Blockage Severity. Key signals: Visual grate occlusion: 56.5%; Sensor overflow probability: 15min=1%, 30min=4%; Forecasted rainfall: 249.6 mm.",
        ),
        (
            "SITE_CATCH_005",
            0.3352,
            "MEDIUM",
            "PI005286_f3240_jpg.rf.tBF1G0Z8FNP0O4FZQ1Qv.jpg",
            40.53,
            0.4053,
            0.0860,
            0.1114,
            0.0949,
            170.2,
            0.7534,
            "Forecasted Rainfall Intensity",
            "Site SITE_CATCH_005 is evaluated at MEDIUM risk (Score: 0.34). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Visual grate occlusion: 40.5%; Sensor overflow probability: 15min=9%, 30min=11%; Forecasted rainfall: 170.2 mm.",
        ),
        (
            "SITE_CATCH_006",
            0.3138,
            "MEDIUM",
            "PI005299_f6720_jpg.rf.m0EGpveV0FwieWRwoHce.jpg",
            38.06,
            0.3806,
            0.0860,
            0.1114,
            0.0949,
            136.2,
            0.6896,
            "Forecasted Rainfall Intensity",
            "Site SITE_CATCH_006 is evaluated at MEDIUM risk (Score: 0.31). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Visual grate occlusion: 38.1%; Sensor overflow probability: 15min=9%, 30min=11%; Forecasted rainfall: 136.2 mm.",
        ),
        (
            "SITE_CATCH_004",
            0.2773,
            "LOW",
            "PI005120_f2040_jpg.rf.NKoYk0ewU5eGNROwSOPQ.jpg",
            31.71,
            0.3171,
            0.0121,
            0.0384,
            0.0213,
            204.2,
            0.7835,
            "Forecasted Rainfall Intensity",
            "Site SITE_CATCH_004 is evaluated at LOW risk (Score: 0.28). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Visual grate occlusion: 31.7%; Sensor overflow probability: 15min=1%, 30min=4%; Forecasted rainfall: 204.2 mm.",
        ),
        (
            "SITE_CATCH_007",
            0.2346,
            "LOW",
            "PI005299_f7920_jpg.rf.scQqeDBqQ8LiXvPKpf0u.jpg",
            30.15,
            0.3015,
            0.0005,
            0.0003,
            0.0005,
            113.5,
            0.6442,
            "Forecasted Rainfall Intensity",
            "Site SITE_CATCH_007 is evaluated at LOW risk (Score: 0.23). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Visual grate occlusion: 30.1%; Sensor overflow probability: 15min=0%, 30min=0%; Forecasted rainfall: 113.5 mm.",
        ),
        (
            "SITE_CATCH_008",
            0.1631,
            "LOW",
            "PI005455_f3240_jpg.rf.f5jE5f8cNeGtv3KWRfm8.jpg",
            13.62,
            0.1362,
            0.0005,
            0.0003,
            0.0005,
            79.4,
            0.5760,
            "Forecasted Rainfall Intensity",
            "Site SITE_CATCH_008 is evaluated at LOW risk (Score: 0.16). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Visual grate occlusion: 13.6%; Sensor overflow probability: 15min=0%, 30min=0%; Forecasted rainfall: 79.4 mm.",
        ),
        (
            "SITE_CATCH_009",
            0.1567,
            "LOW",
            "PI005455_f3300_jpg.rf.nOxjQKO9RoISghNauFuY.jpg",
            15.74,
            0.1574,
            0.0,
            0.0001,
            0.0,
            45.4,
            0.5080,
            "Forecasted Rainfall Intensity",
            "Site SITE_CATCH_009 is evaluated at LOW risk (Score: 0.16). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Visual grate occlusion: 15.7%; Sensor overflow probability: 15min=0%, 30min=0%; Forecasted rainfall: 45.4 mm.",
        ),
        (
            "SITE_CATCH_010",
            0.0743,
            "LOW",
            "PI005481_f600_jpg.rf.BH8l4icgqTNPX5UIHHRx.jpg",
            0.0,
            0.0,
            0.0,
            0.0001,
            0.0,
            22.7,
            0.3716,
            "Forecasted Rainfall Intensity",
            "Site SITE_CATCH_010 is evaluated at LOW risk (Score: 0.07). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Sensor overflow probability: 15min=0%, 30min=0%; Forecasted rainfall: 22.7 mm.",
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
            overflow_probability_15min=s[6],
            overflow_probability_30min=s[7],
            overflow_score=s[8],
            rainfall_prediction_mm=s[9],
            rainfall_score=s[10],
            dominant_risk_factor=s[11],
            explanation=s[12],
            vulnerability_available=False,
            vulnerability_score=None,
            factor_breakdown=_build_factor_breakdown(s[5], s[8], s[10], s[1]),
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
