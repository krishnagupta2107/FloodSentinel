import type {
  AlertDispatchListResponse,
  AlertDispatchRecord,
  AlertDispatchRequest,
  BlockageDetectResponse,
  DemoRiskResponse,
  FusionWeightsInput,
  HealthResponse,
  OverflowPredictResponse,
  OverflowTelemetryInput,
  PipelineAssessResponse,
  RainfallPredictRequest,
  RainfallPredictResponse,
  RankAlertsResponse,
  SampleImagesResponse,
  SiteAlertInput,
  SubdivisionsResponse,
} from '../types/api';

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${BASE_URL}${path}`;
  const isFormData = options?.body instanceof FormData;
  const res = await fetch(url, {
    ...options,
    headers: {
      ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
      ...(options?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  /** GET /api/health */
  health(): Promise<HealthResponse> {
    return request<HealthResponse>('/api/health');
  },

  /** POST /api/blockage/detect — YOLOv8 CCTV blockage detection on uploaded image */
  detectBlockage(file: File, conf = 0.25): Promise<BlockageDetectResponse> {
    const form = new FormData();
    form.append('file', file);
    return request<BlockageDetectResponse>(`/api/blockage/detect?conf=${encodeURIComponent(conf)}`, {
      method: 'POST',
      body: form,
    });
  },

  /** GET /api/blockage/samples — List sample CCTV test images */
  getSampleImages(limit = 18): Promise<SampleImagesResponse> {
    return request<SampleImagesResponse>(`/api/blockage/samples?limit=${limit}`);
  },

  /** POST /api/blockage/detect-sample — Run YOLOv8 on a sample test image */
  detectSampleBlockage(imageName: string, conf = 0.25): Promise<BlockageDetectResponse> {
    return request<BlockageDetectResponse>(
      `/api/blockage/detect-sample?image_name=${encodeURIComponent(imageName)}&conf=${encodeURIComponent(conf)}`,
      { method: 'POST' },
    );
  },

  /** Helper URL for sample image preview */
  sampleImageUrl(imageName: string): string {
    return `${BASE_URL}/api/blockage/sample-image/${encodeURIComponent(imageName)}`;
  },

  /** GET /api/risk/subdivisions — Exact meteorological subdivisions supported by Model 3 */
  getSubdivisions(): Promise<SubdivisionsResponse> {
    return request<SubdivisionsResponse>('/api/risk/subdivisions');
  },

  /** POST /api/risk/predict — Rainfall forecasting */
  predictRainfall(payload: RainfallPredictRequest): Promise<RainfallPredictResponse> {
    return request<RainfallPredictResponse>('/api/risk/predict', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  /** POST /api/risk/overflow — Overflow onset prediction */
  predictOverflow(payload: OverflowTelemetryInput): Promise<OverflowPredictResponse> {
    return request<OverflowPredictResponse>('/api/risk/overflow', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  /** POST /api/alerts/rank — Multi-modal risk fusion ranking */
  rankAlerts(sites: SiteAlertInput[], weights?: FusionWeightsInput): Promise<RankAlertsResponse> {
    return request<RankAlertsResponse>('/api/alerts/rank', {
      method: 'POST',
      body: JSON.stringify(weights ? { sites, weights } : { sites }),
    });
  },

  /** GET /api/demo/risk — Synthetic demo risk evaluation */
  demoRisk(): Promise<DemoRiskResponse> {
    return request<DemoRiskResponse>('/api/demo/risk');
  },

  /** GET /api/alerts/dispatch — Fetch persisted alert acknowledgements */
  getDispatches(): Promise<AlertDispatchListResponse> {
    return request<AlertDispatchListResponse>('/api/alerts/dispatch');
  },

  /** POST /api/alerts/dispatch/{siteId} — Persist crew dispatch/acknowledgement */
  dispatchAlert(siteId: string, payload: AlertDispatchRequest): Promise<AlertDispatchRecord> {
    return request<AlertDispatchRecord>(`/api/alerts/dispatch/${encodeURIComponent(siteId)}`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  /** DELETE /api/alerts/dispatch/{siteId} — Clear alert dispatch */
  clearDispatch(siteId: string): Promise<{ site_id: string; cleared: boolean }> {
    return request<{ site_id: string; cleared: boolean }>(
      `/api/alerts/dispatch/${encodeURIComponent(siteId)}`,
      { method: 'DELETE' },
    );
  },

  /** POST /api/pipeline/assess — Single-request end-to-end assessment */
  assessPipeline(form: FormData): Promise<PipelineAssessResponse> {
    return request<PipelineAssessResponse>('/api/pipeline/assess', {
      method: 'POST',
      body: form,
    });
  },
};
