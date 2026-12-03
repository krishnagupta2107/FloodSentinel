import type { DemoRiskResponse, FactorBreakdownItem, SiteRankOutput } from '../types/api';

function buildFactorBreakdown(
  blockage: number,
  overflow: number,
  rainfall: number,
  total: number,
): Record<string, FactorBreakdownItem> {
  const entries: Array<[string, number, number]> = [
    ['blockage', blockage, 0.35],
    ['overflow', overflow, 0.45],
    ['rainfall', rainfall, 0.2],
  ];
  const breakdown: Record<string, FactorBreakdownItem> = {};
  for (const [key, rawScore, weight] of entries) {
    const contrib = Number((rawScore * weight).toFixed(4));
    const share = total > 0 ? Number(((contrib / total) * 100).toFixed(1)) : 0;
    breakdown[key] = {
      raw_score: Number(rawScore.toFixed(4)),
      weight,
      weighted_contribution: contrib,
      percentage_share: share,
    };
  }
  return breakdown;
}

interface DemoSeed {
  rank: number;
  site_id: string;
  risk_score: number;
  risk_level: string;
  image_name: string;
  occlusion_percentage: number;
  blockage_score: number;
  overflow_probability_15min: number;
  overflow_probability_30min: number;
  overflow_score: number;
  rainfall_prediction_mm: number;
  rainfall_score: number;
  dominant_risk_factor: string;
  explanation: string;
}

const DEMO_SEEDS: DemoSeed[] = [
  {
    rank: 1,
    site_id: 'SITE_CATCH_001',
    risk_score: 0.7447,
    risk_level: 'HIGH',
    image_name: 'PI010537_f2280_jpg.rf.BEmaU4vPHpgIcPSiyjbf.jpg',
    occlusion_percentage: 83.28,
    blockage_score: 0.8328,
    overflow_probability_15min: 0.5024,
    overflow_probability_30min: 0.7257,
    overflow_score: 0.5805,
    rainfall_prediction_mm: 544.6,
    rainfall_score: 0.9599,
    dominant_risk_factor: 'CCTV Grate Blockage Severity',
    explanation:
      'Site SITE_CATCH_001 is evaluated at HIGH risk (Score: 0.74). Primary risk driver: CCTV Grate Blockage Severity. Key signals: Visual grate occlusion: 83.3%; Sensor overflow probability: 15min=50%, 30min=73%; Forecasted rainfall: 544.6 mm.',
  },
  {
    rank: 2,
    site_id: 'SITE_CATCH_002',
    risk_score: 0.5419,
    risk_level: 'MEDIUM',
    image_name: 'PI010542_f5580_jpg.rf.5oDZ6ruUjDo5XeaW3BpU.jpg',
    occlusion_percentage: 61.56,
    blockage_score: 0.6156,
    overflow_probability_15min: 0.232,
    overflow_probability_30min: 0.4838,
    overflow_score: 0.3201,
    rainfall_prediction_mm: 363.1,
    rainfall_score: 0.9118,
    dominant_risk_factor: 'CCTV Grate Blockage Severity',
    explanation:
      'Site SITE_CATCH_002 is evaluated at MEDIUM risk (Score: 0.54). Primary risk driver: CCTV Grate Blockage Severity. Key signals: Visual grate occlusion: 61.6%; Sensor overflow probability: 15min=23%, 30min=48%; Forecasted rainfall: 363.1 mm.',
  },
  {
    rank: 3,
    site_id: 'SITE_CATCH_003',
    risk_score: 0.372,
    risk_level: 'MEDIUM',
    image_name: 'PI035373_f9540_jpg.rf.h86BDdrLXha0TPBmwtNr.jpg',
    occlusion_percentage: 56.49,
    blockage_score: 0.5649,
    overflow_probability_15min: 0.0121,
    overflow_probability_30min: 0.0384,
    overflow_score: 0.0213,
    rainfall_prediction_mm: 249.6,
    rainfall_score: 0.8236,
    dominant_risk_factor: 'CCTV Grate Blockage Severity',
    explanation:
      'Site SITE_CATCH_003 is evaluated at MEDIUM risk (Score: 0.37). Primary risk driver: CCTV Grate Blockage Severity. Key signals: Visual grate occlusion: 56.5%; Sensor overflow probability: 15min=1%, 30min=4%; Forecasted rainfall: 249.6 mm.',
  },
  {
    rank: 4,
    site_id: 'SITE_CATCH_005',
    risk_score: 0.3352,
    risk_level: 'MEDIUM',
    image_name: 'PI005286_f3240_jpg.rf.tBF1G0Z8FNP0O4FZQ1Qv.jpg',
    occlusion_percentage: 40.53,
    blockage_score: 0.4053,
    overflow_probability_15min: 0.086,
    overflow_probability_30min: 0.1114,
    overflow_score: 0.0949,
    rainfall_prediction_mm: 170.2,
    rainfall_score: 0.7534,
    dominant_risk_factor: 'Forecasted Rainfall Intensity',
    explanation:
      'Site SITE_CATCH_005 is evaluated at MEDIUM risk (Score: 0.34). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Visual grate occlusion: 40.5%; Sensor overflow probability: 15min=9%, 30min=11%; Forecasted rainfall: 170.2 mm.',
  },
  {
    rank: 5,
    site_id: 'SITE_CATCH_006',
    risk_score: 0.3138,
    risk_level: 'MEDIUM',
    image_name: 'PI005299_f6720_jpg.rf.m0EGpveV0FwieWRwoHce.jpg',
    occlusion_percentage: 38.06,
    blockage_score: 0.3806,
    overflow_probability_15min: 0.086,
    overflow_probability_30min: 0.1114,
    overflow_score: 0.0949,
    rainfall_prediction_mm: 136.2,
    rainfall_score: 0.6896,
    dominant_risk_factor: 'Forecasted Rainfall Intensity',
    explanation:
      'Site SITE_CATCH_006 is evaluated at MEDIUM risk (Score: 0.31). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Visual grate occlusion: 38.1%; Sensor overflow probability: 15min=9%, 30min=11%; Forecasted rainfall: 136.2 mm.',
  },
  {
    rank: 6,
    site_id: 'SITE_CATCH_004',
    risk_score: 0.2773,
    risk_level: 'LOW',
    image_name: 'PI005120_f2040_jpg.rf.NKoYk0ewU5eGNROwSOPQ.jpg',
    occlusion_percentage: 31.71,
    blockage_score: 0.3171,
    overflow_probability_15min: 0.0121,
    overflow_probability_30min: 0.0384,
    overflow_score: 0.0213,
    rainfall_prediction_mm: 204.2,
    rainfall_score: 0.7835,
    dominant_risk_factor: 'Forecasted Rainfall Intensity',
    explanation:
      'Site SITE_CATCH_004 is evaluated at LOW risk (Score: 0.28). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Visual grate occlusion: 31.7%; Sensor overflow probability: 15min=1%, 30min=4%; Forecasted rainfall: 204.2 mm.',
  },
  {
    rank: 7,
    site_id: 'SITE_CATCH_007',
    risk_score: 0.2346,
    risk_level: 'LOW',
    image_name: 'PI005299_f7920_jpg.rf.scQqeDBqQ8LiXvPKpf0u.jpg',
    occlusion_percentage: 30.15,
    blockage_score: 0.3015,
    overflow_probability_15min: 0.0005,
    overflow_probability_30min: 0.0003,
    overflow_score: 0.0005,
    rainfall_prediction_mm: 113.5,
    rainfall_score: 0.6442,
    dominant_risk_factor: 'Forecasted Rainfall Intensity',
    explanation:
      'Site SITE_CATCH_007 is evaluated at LOW risk (Score: 0.23). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Visual grate occlusion: 30.1%; Sensor overflow probability: 15min=0%, 30min=0%; Forecasted rainfall: 113.5 mm.',
  },
  {
    rank: 8,
    site_id: 'SITE_CATCH_008',
    risk_score: 0.1631,
    risk_level: 'LOW',
    image_name: 'PI005455_f3240_jpg.rf.f5jE5f8cNeGtv3KWRfm8.jpg',
    occlusion_percentage: 13.62,
    blockage_score: 0.1362,
    overflow_probability_15min: 0.0005,
    overflow_probability_30min: 0.0003,
    overflow_score: 0.0005,
    rainfall_prediction_mm: 79.4,
    rainfall_score: 0.576,
    dominant_risk_factor: 'Forecasted Rainfall Intensity',
    explanation:
      'Site SITE_CATCH_008 is evaluated at LOW risk (Score: 0.16). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Visual grate occlusion: 13.6%; Sensor overflow probability: 15min=0%, 30min=0%; Forecasted rainfall: 79.4 mm.',
  },
  {
    rank: 9,
    site_id: 'SITE_CATCH_009',
    risk_score: 0.1567,
    risk_level: 'LOW',
    image_name: 'PI005455_f3300_jpg.rf.nOxjQKO9RoISghNauFuY.jpg',
    occlusion_percentage: 15.74,
    blockage_score: 0.1574,
    overflow_probability_15min: 0.0,
    overflow_probability_30min: 0.0001,
    overflow_score: 0.0,
    rainfall_prediction_mm: 45.4,
    rainfall_score: 0.508,
    dominant_risk_factor: 'Forecasted Rainfall Intensity',
    explanation:
      'Site SITE_CATCH_009 is evaluated at LOW risk (Score: 0.16). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Visual grate occlusion: 15.7%; Sensor overflow probability: 15min=0%, 30min=0%; Forecasted rainfall: 45.4 mm.',
  },
  {
    rank: 10,
    site_id: 'SITE_CATCH_010',
    risk_score: 0.0743,
    risk_level: 'LOW',
    image_name: 'PI005481_f600_jpg.rf.BH8l4icgqTNPX5UIHHRx.jpg',
    occlusion_percentage: 0.0,
    blockage_score: 0.0,
    overflow_probability_15min: 0.0,
    overflow_probability_30min: 0.0001,
    overflow_score: 0.0,
    rainfall_prediction_mm: 22.7,
    rainfall_score: 0.3716,
    dominant_risk_factor: 'Forecasted Rainfall Intensity',
    explanation:
      'Site SITE_CATCH_010 is evaluated at LOW risk (Score: 0.07). Primary risk driver: Forecasted Rainfall Intensity. Key signals: Sensor overflow probability: 15min=0%, 30min=0%; Forecasted rainfall: 22.7 mm.',
  },
];

const rankedSites: SiteRankOutput[] = DEMO_SEEDS.map((s) => ({
  rank: s.rank,
  site_id: s.site_id,
  risk_score: s.risk_score,
  composite_risk_score: s.risk_score,
  risk_level: s.risk_level,
  image_name: s.image_name,
  occlusion_percentage: s.occlusion_percentage,
  blockage_score: s.blockage_score,
  overflow_probability_15min: s.overflow_probability_15min,
  overflow_probability_30min: s.overflow_probability_30min,
  overflow_score: s.overflow_score,
  rainfall_prediction_mm: s.rainfall_prediction_mm,
  rainfall_score: s.rainfall_score,
  vulnerability_score: null,
  vulnerability_available: false,
  dominant_risk_factor: s.dominant_risk_factor,
  explanation: s.explanation,
  factor_breakdown: buildFactorBreakdown(
    s.blockage_score,
    s.overflow_score,
    s.rainfall_score,
    s.risk_score,
  ),
  is_demo_data: true,
  components: {
    blockage: s.blockage_score,
    overflow: s.overflow_score,
    rainfall: s.rainfall_score,
  },
}));

export const FALLBACK_DEMO_DATA: DemoRiskResponse = {
  total_sites: rankedSites.length,
  is_demo_data: true,
  notice:
    'DEMO DATA NOTICE: The underlying ML models (YOLO, XGBoost, LSTM) are real and fully trained. However, the catch basin site IDs and sensor-to-camera bindings in this demonstration are synthetic scenarios. Production usage requires mapping real IoT telemetry streams to specific municipal GIS sites.',
  demo_warning:
    'DEMO DATA NOTICE: The underlying ML models (YOLO, XGBoost, LSTM) are real and fully trained. However, the catch basin site IDs and sensor-to-camera bindings in this demonstration are synthetic scenarios. Production usage requires mapping real IoT telemetry streams to specific municipal GIS sites.',
  ranked_sites: rankedSites,
};
