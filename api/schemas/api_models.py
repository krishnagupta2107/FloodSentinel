"""
Pydantic API request and response models for FloodSentinel.
"""

from typing import Any

from pydantic import BaseModel, Field, field_validator


class ModelReadiness(BaseModel):
    blockage: bool = Field(
        False, description="Whether the YOLOv8 blockage detector is loaded"
    )
    rainfall: bool = Field(
        ..., description="Whether the rainfall predictor models are loaded"
    )
    overflow: bool = Field(
        ..., description="Whether the overflow predictor models are loaded"
    )
    fusion: bool = Field(
        ..., description="Whether the multi-modal fusion engine is ready"
    )


class HealthResponse(BaseModel):
    status: str = Field("ok", description="Overall API service status")
    service: str = Field("FloodSentinel API", description="Service name")
    version: str = Field("1.0.0", description="API version")
    models: ModelReadiness = Field(
        ..., description="Readiness status of underlying ML models"
    )


class BoundingBoxDetection(BaseModel):
    class_id: int = Field(..., description="YOLO class index")
    class_name: str = Field(
        ..., description="Detected class label ('Defects' or 'Sewage blockage')"
    )
    confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Detection confidence score"
    )
    bbox: list[int] = Field(
        ..., min_length=4, max_length=4, description="Bounding box [x1, y1, x2, y2]"
    )


class BlockageDetectResponse(BaseModel):
    filename: str = Field(..., description="Analyzed image filename")
    image_width: int = Field(..., ge=0, description="Original image width in pixels")
    image_height: int = Field(..., ge=0, description="Original image height in pixels")
    occlusion_percentage: float = Field(
        ..., ge=0.0, le=100.0, description="Estimated grate occlusion %"
    )
    blockage_score: float = Field(
        ..., ge=0.0, le=1.0, description="Normalized blockage risk score"
    )
    severity: str = Field(
        ..., description="Blockage severity tier: Low, Medium, High, Critical"
    )
    grate_box: list[int] | None = Field(
        None, description="Estimated outer grate bounding box [x1, y1, x2, y2]"
    )
    detections: list[BoundingBoxDetection] = Field(
        default_factory=list, description="YOLO detections"
    )
    annotated_image_base64: str | None = Field(
        None, description="Base64-encoded JPEG with detection overlays"
    )


class SampleImageInfo(BaseModel):
    image_name: str = Field(..., description="Sample test image filename")
    occlusion_percentage: float = Field(
        ..., ge=0.0, le=100.0, description="Precomputed occlusion %"
    )
    severity: str = Field(..., description="Severity label")
    image_url: str = Field(..., description="Relative API URL to fetch raw image")


class SampleImagesResponse(BaseModel):
    total: int = Field(..., description="Total sample images available")
    samples: list[SampleImageInfo] = Field(default_factory=list)


class SubdivisionsResponse(BaseModel):
    total: int = Field(..., description="Total supported meteorological subdivisions")
    subdivisions: list[str] = Field(
        default_factory=list, description="Valid subdivision names"
    )


class RainfallPredictRequest(BaseModel):
    subdivision: str = Field(
        ...,
        description="Meteorological subdivision name (e.g. 'ANDAMAN & NICOBAR ISLANDS')",
        examples=["ANDAMAN & NICOBAR ISLANDS"],
    )
    target_month: int = Field(
        ...,
        ge=1,
        le=12,
        description="Target calendar month for rainfall prediction (1 to 12)",
        examples=[1],
    )
    rainfall_lags: list[float] = Field(
        ...,
        description="Previous 12 months historical rainfall sequence in mm, ordered [LAG_12, ..., LAG_1]",
        examples=[
            [10.0, 20.0, 15.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0, 110.0]
        ],
    )

    @field_validator("rainfall_lags")
    @classmethod
    def validate_rainfall_lags(cls, v: list[float]) -> list[float]:
        if len(v) != 12:
            raise ValueError(
                f"Exactly 12 monthly rainfall values required, got {len(v)}"
            )
        for i, val in enumerate(v):
            if val < 0.0:
                raise ValueError(
                    f"Rainfall lag value at index {i} cannot be negative: {val}"
                )
        return v


class RainfallPredictResponse(BaseModel):
    subdivision: str = Field(..., description="Subdivision name")
    target_month: int = Field(..., description="Target calendar month")
    xgboost_prediction_mm: float = Field(
        ..., description="Predicted rainfall in mm from XGBoost model"
    )
    lstm_prediction_mm: float = Field(
        ..., description="Predicted rainfall in mm from LSTM model"
    )
    average_prediction_mm: float = Field(
        ..., description="Ensemble average predicted rainfall in mm"
    )


class OverflowTelemetryInput(BaseModel):
    water_level_cm: float = Field(
        ...,
        ge=0.0,
        description="Current water level measured in catch basin (cm)",
        examples=[85.0],
    )
    rise_rate_cm_per_15min: float = Field(
        ..., description="Rate of water level rise in cm per 15 minutes", examples=[6.0]
    )
    rainfall_mm_per_hr: float = Field(
        ...,
        ge=0.0,
        description="Current localized rainfall intensity (mm/hr)",
        examples=[25.0],
    )
    cumulative_rain_6hr_mm: float = Field(
        ...,
        ge=0.0,
        description="Cumulative rainfall over past 6 hours (mm)",
        examples=[50.0],
    )
    cumulative_rain_24hr_mm: float = Field(
        ...,
        ge=0.0,
        description="Cumulative rainfall over past 24 hours (mm)",
        examples=[100.0],
    )
    pipe_diameter_mm: float = Field(
        ..., gt=0.0, description="Outflow drain pipe diameter in mm", examples=[600.0]
    )
    pipe_material: str = Field(
        ...,
        description="Pipe material (Cast Iron, Concrete, PVC)",
        examples=["Concrete"],
    )
    pipe_slope: float = Field(
        ..., ge=0.0, description="Pipe hydraulic gradient/slope", examples=[0.02]
    )
    elevation_m: float = Field(
        ...,
        description="Site topographic elevation above sea level in meters",
        examples=[10.0],
    )
    month: int = Field(
        ..., ge=1, le=12, description="Current calendar month (1 to 12)", examples=[7]
    )

    @field_validator("pipe_material")
    @classmethod
    def validate_pipe_material(cls, v: str) -> str:
        valid = {"cast iron", "concrete", "pvc"}
        cleaned = v.strip().lower()
        if cleaned not in valid:
            raise ValueError(
                f"Invalid pipe_material '{v}'. Must be one of: Cast Iron, Concrete, PVC"
            )
        mapping = {"cast iron": "Cast Iron", "concrete": "Concrete", "pvc": "PVC"}
        return mapping[cleaned]


class OverflowPredictResponse(BaseModel):
    overflow_probability_15min: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Probability of overflow onset in next 15 minutes",
    )
    overflow_probability_30min: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Probability of overflow onset in next 30 minutes",
    )
    overflow_score: float = Field(
        ..., ge=0.0, le=1.0, description="Weighted composite overflow risk score"
    )


class FusionWeightsInput(BaseModel):
    blockage_weight: float = Field(
        0.35, ge=0.0, description="Weight for CCTV grate blockage score"
    )
    overflow_weight: float = Field(
        0.45, ge=0.0, description="Weight for sensor telemetry overflow score"
    )
    rainfall_weight: float = Field(
        0.20, ge=0.0, description="Weight for forecasted rainfall risk score"
    )
    vulnerability_weight: float = Field(
        0.00, ge=0.0, description="Weight for site vulnerability score (optional)"
    )
    overflow_15min_weight: float = Field(
        0.65, ge=0.0, description="Weight for 15-min overflow horizon"
    )
    overflow_30min_weight: float = Field(
        0.35, ge=0.0, description="Weight for 30-min overflow horizon"
    )


class SiteAlertInput(BaseModel):
    site_id: str = Field(
        ..., description="Unique drainage site identifier", examples=["SITE_001"]
    )
    image_name: str | None = Field(
        None, description="Associated CCTV inspection image filename"
    )
    occlusion_percentage: float | None = Field(
        None,
        ge=0.0,
        le=100.0,
        description="Grate blockage occlusion percentage (0.0 - 100.0%)",
    )
    overflow: OverflowTelemetryInput | None = Field(
        None, description="Raw underground sensor telemetry readings"
    )
    overflow_probability_15min: float | None = Field(
        None, ge=0.0, le=1.0, description="Precomputed 15-min overflow probability"
    )
    overflow_probability_30min: float | None = Field(
        None, ge=0.0, le=1.0, description="Precomputed 30-min overflow probability"
    )
    rainfall: RainfallPredictRequest | None = Field(
        None, description="Raw meteorological rainfall forecast request"
    )
    rainfall_prediction_mm: float | None = Field(
        None, ge=0.0, description="Precomputed rainfall forecast in mm"
    )
    vulnerability_score: float | None = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Optional site vulnerability index (0.0 to 1.0)",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Custom metadata for the site"
    )


class RankAlertsRequest(BaseModel):
    sites: list[SiteAlertInput] = Field(
        ..., min_length=1, description="List of drainage sites to evaluate and rank"
    )
    weights: FusionWeightsInput | None = Field(
        None, description="Optional custom weights for multi-modal fusion"
    )


class SiteRankOutput(BaseModel):
    rank: int = Field(..., description="Priority rank (1 = highest urgency)")
    site_id: str = Field(..., description="Unique site identifier")
    risk_score: float = Field(
        ..., ge=0.0, le=1.0, description="Unified composite risk score (0.0 to 1.0)"
    )
    composite_risk_score: float | None = Field(
        None, ge=0.0, le=1.0, description="Alias for unified risk score"
    )
    risk_level: str = Field(
        ..., description="Risk category: LOW, MEDIUM, HIGH, CRITICAL"
    )
    image_name: str | None = Field(None, description="Associated CCTV image name")
    occlusion_percentage: float | None = Field(
        None, description="Raw grate blockage percentage"
    )
    blockage_score: float = Field(
        ..., ge=0.0, le=1.0, description="Normalized blockage score"
    )
    overflow_probability_15min: float | None = Field(
        None, description="15-minute overflow probability"
    )
    overflow_probability_30min: float | None = Field(
        None, description="30-minute overflow probability"
    )
    overflow_score: float = Field(
        ..., ge=0.0, le=1.0, description="Composite overflow score"
    )
    rainfall_prediction_mm: float | None = Field(
        None, description="Forecasted rainfall volume in mm"
    )
    rainfall_score: float = Field(
        ..., ge=0.0, le=1.0, description="Normalized empirical rainfall score"
    )
    vulnerability_score: float | None = Field(
        None, description="Vulnerability score if available"
    )
    vulnerability_available: bool = Field(
        False, description="Whether vulnerability data was supplied"
    )
    dominant_risk_factor: str = Field(..., description="Primary risk driver")
    explanation: str = Field(..., description="Automated natural-language summary")
    factor_breakdown: dict[str, Any] = Field(
        default_factory=dict, description="Detailed score and weight contributions"
    )

    def model_post_init(self, __context: Any, /) -> None:
        if self.composite_risk_score is None:
            self.composite_risk_score = self.risk_score


class RankAlertsResponse(BaseModel):
    total_sites: int = Field(
        ..., description="Total number of evaluated drainage sites"
    )
    ranked_sites: list[SiteRankOutput] = Field(
        ..., description="Ranked list of drainage sites in descending risk order"
    )


class DemoRiskResponse(BaseModel):
    is_demo_data: bool = Field(
        True, description="Flag indicating data is synthetic demonstration data"
    )
    notice: str = Field(..., description="Data provenance clarification notice")
    demo_warning: str | None = Field(
        None, description="Alias for data provenance notice"
    )
    total_sites: int = Field(..., description="Total demo sites evaluated")
    ranked_sites: list[SiteRankOutput] = Field(..., description="Ranked demo sites")

    def model_post_init(self, __context: Any, /) -> None:
        if self.demo_warning is None:
            self.demo_warning = self.notice


class AlertDispatchRequest(BaseModel):
    dispatched: bool = Field(
        True, description="Whether the alert is acknowledged/dispatched"
    )
    operator: str | None = Field(
        None, max_length=120, description="Dispatching operator name or crew ID"
    )
    notes: str | None = Field(None, max_length=500, description="Dispatch action notes")


class AlertDispatchRecord(BaseModel):
    site_id: str
    dispatched: bool
    operator: str | None = None
    notes: str | None = None
    updated_at: str


class AlertDispatchListResponse(BaseModel):
    dispatches: dict[str, AlertDispatchRecord] = Field(default_factory=dict)


class PipelineAssessResponse(BaseModel):
    site: SiteRankOutput
    blockage: BlockageDetectResponse | None = None
    rainfall: RainfallPredictResponse | None = None
    overflow: OverflowPredictResponse | None = None
