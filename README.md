# FloodSentinel 🌊

![CI](https://github.com/krishnagupta2107/FloodSentinel/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Frontend](https://img.shields.io/badge/frontend-React%20%7C%20Vite%20%7C%20Vercel-black)
![Backend](https://img.shields.io/badge/backend-FastAPI%20%7C%20Azure%20Container%20Apps-0078D4)
![Model](https://img.shields.io/badge/model-YOLOv8m%20%7C%20XGBoost%20%7C%20LSTM-orange)
![License](https://img.shields.io/badge/license-MIT-green)

**AI-powered storm drain blockage detection and flash-flood early warning.**  
Detects blockages in CCTV drain footage, estimates grate occlusion severity, forecasts regional rainfall and drain overflow onset, and feeds a multi-modal risk fusion engine to prioritize municipal maintenance before floods start.

> **Live Deployments:**
> - 🌐 **Interactive Web Dashboard (Vercel):** [https://flood-sentinel-psi.vercel.app/](https://flood-sentinel-psi.vercel.app/)
> - ⚡ **FastAPI Backend (Azure Container Apps):** [https://floodsentinel-api.ashycliff-ff7104f9.centralindia.azurecontainerapps.io](https://floodsentinel-api.ashycliff-ff7104f9.centralindia.azurecontainerapps.io)
> - 📖 **Interactive Swagger API Docs:** [https://floodsentinel-api.ashycliff-ff7104f9.centralindia.azurecontainerapps.io/docs](https://floodsentinel-api.ashycliff-ff7104f9.centralindia.azurecontainerapps.io/docs)

> B.Tech CSE (AIML) Mini-Project — GLA University, Mathura | Team 166  
> **Team:** Krishna Gupta (Team Leader) · Adarsh Katara · Prince Soni  
> **Mentor:** Dr. Anuja Bhargava

---

## What It Does

| Stage | Model / Module | What happens |
|-------|----------------|--------------|
| 📷 **Model 1 — Detect & Estimate** | YOLOv8m + OpenCV | Detects `Defects` and `Sewage blockage` in CCTV drain frames and calculates grate occlusion % |
| 🌊 **Model 2 — Overflow Onset** | XGBoost (15m & 30m) | Predicts 15-minute and 30-minute drain surcharge/overflow probabilities from hydraulic sensor telemetry |
| 🌧️ **Model 3 — Rainfall Forecast** | XGBoost + LSTM (Keras) | Forecasts next-month rainfall (mm) from a 12-month historical sequence and meteorological subdivision |
| ⚡ **Multi-Modal Risk Fusion** | RiskFusionEngine & Ranker | Combines blockage, overflow, rainfall, and optional vulnerability into calibrated `[0, 1]` scores and priority ranks |
| 🗺️ **Command Dashboard** | React + Leaflet + Recharts | Displays interactive maps, site inspections, live inference pages, and SQLite-backed crew dispatch tracking |

---

## Architecture

```text
CCTV Drain Image ──► YOLOv8m ──► Occlusion % (0–100) ─────────────────────────┐
                                                                              ▼
Sensor Telemetry ──► XGBoost (15m / 30m) ──► Overflow Score (0–1) ─────► RiskFusionEngine ──► Ranked Sites & Dispatch
                                                                              ▲
12-Mo Rainfall ────► XGBoost + LSTM ──► Forecast (mm) ──► Percentile Score ───┘
```

**YOLO Detected Classes:** `Defects` · `Sewage blockage`

---

## Model Evaluation Results

### Model 1: YOLOv8m Optimized Drain Detector (50 epochs, 999 images)

| Metric | Score |
|--------|-------|
| mAP@0.5 | 0.686 |
| mAP@0.5:0.95 | 0.403 |

### Model 2: Overflow Onset Prediction (XGBoost 15-min & 30-min)

Dual `XGBClassifier` models (`n_estimators=300`, `max_depth=6`, `learning_rate=0.05`, `eval_metric="aucpr"`) trained on chronological underground sensor telemetry (`350,400` rows, `12` hydraulic, rainfall, and one-hot `pipe_material` features) to predict **15-minute** and **30-minute** overflow onset probabilities (`models/xgboost_overflow_15min.pkl`, `models/xgboost_overflow_30min.pkl`):

| Horizon | Test Samples | Precision | Recall | F1-Score | PR-AUC |
|---|---|---|---|---|---|
| **15-min Onset** (threshold `0.9872`) | 113,235 (314 positives) | 0.4108 | 0.7261 | 0.5247 | 0.5134 |
| **15-min Onset** (threshold `0.50`) | 113,235 (314 positives) | 0.2142 | 0.9522 | 0.3497 | 0.5134 |

- **30-min Onset Model:** Trained on `193,790` rows (`1,065` positives) with tuned threshold `0.9794` (`models/thresholds.pkl`), combined into the fusion score via $0.65 \times p_{\text{15min}} + 0.35 \times p_{\text{30min}}$.
- **Inference Module:** `src/floodsentinel/risk/overflow_predictor.py`
- **Training Notebook:** `notebooks/02_Xgboost.ipynb`

### Model 3: Rainfall Forecasting (Chronological Test Split)

Evaluated across Indian meteorological subdivisions using a 12-month lookback window (`LAG_12` … `LAG_1`):

| Model | MAE (mm) | RMSE (mm) | R² |
|---|---|---|---|
| **XGBoost** | 43.6052 | 73.9722 | 0.8068 |
| **LSTM (Subdivision-Aware)** | 43.3720 | 70.4140 | 0.8249 |
| **XGBoost + LSTM Average** | **42.4741** | **70.4339** | **0.8248** |

- **Prediction Module:** `src/floodsentinel/models/rainfall_predictor.py`
- **Evaluation Module:** `src/floodsentinel/models/evaluate_rainfall.py`

---

## Risk Fusion & Prioritisation

The **Risk Fusion & Prioritisation Module** (`src/floodsentinel/risk/`) combines visual inspections, sensor telemetry, and meteorological forecasts into a unified **Risk Score (`0.0` to `1.0`)**:

$$\text{Risk Score} = w_{\text{blockage}} \cdot S_{\text{blockage}} + w_{\text{overflow}} \cdot S_{\text{overflow}} + w_{\text{rainfall}} \cdot S_{\text{rainfall}} + w_{\text{vulnerability}} \cdot S_{\text{vulnerability}}$$

Active weights dynamically re-normalize so $\sum w_i = 1.0$.

### Sub-Scores & Default Weights

1. **Blockage Score ($S_{\text{blockage}}$, default $w = 0.35$):**
   $$S_{\text{blockage}} = \text{clamp}\left(\frac{\text{occlusion\_percentage}}{100.0}, 0.0, 1.0\right)$$
2. **Overflow Score ($S_{\text{overflow}}$, default $w = 0.45$):**
   $$S_{\text{overflow}} = 0.65 \times p_{\text{15min}} + 0.35 \times p_{\text{30min}}$$
3. **Rainfall Score ($S_{\text{rainfall}}$, default $w = 0.20$):** Empirical percentile rank against the historical rainfall distribution.
4. **Vulnerability Score ($S_{\text{vulnerability}}$, default $w = 0.00$, optional):** Physical/demographic vulnerability index (`0.0`–`1.0`) when supplied.

### Risk Classification Thresholds

| Risk Level | Score Range | Operational Response |
|---|---|---|
| **LOW** | $0.00 - 0.29$ | Routine scheduled monitoring |
| **MEDIUM** | $0.30 - 0.59$ | Heightened telemetry inspection |
| **HIGH** | $0.60 - 0.79$ | Pre-emptive maintenance dispatch |
| **CRITICAL** | $0.80 - 1.00$ | Immediate emergency crew deployment |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Computer Vision | PyTorch · Ultralytics YOLOv8m · OpenCV (`opencv-python-headless`) |
| Tabular & Time-Series ML | XGBoost · TensorFlow/Keras (CPU LSTM) · scikit-learn · joblib |
| Backend API | FastAPI · Uvicorn · Pydantic |
| Persistence | SQLite (`data/floodsentinel.db`) for crew alert dispatches |
| Frontend Dashboard | React 18 · TypeScript · Vite · Leaflet (`react-leaflet`) · Recharts · Lucide Icons |
| Deployment | Docker · Azure Container Apps (`2.0 Gi` RAM) · Vercel |

---

## Roadmap

- [x] YOLOv8 baseline (Nano) — mAP 0.689
- [x] Occlusion % estimation from grate & blockage boxes
- [x] YOLOv8m optimized model (`runs/detect/flood_sentinels_optimized_m-4/weights/best.pt`)
- [x] Rainfall forecasting ensemble (XGBoost + subdivision-aware LSTM)
- [x] Sensor overflow onset prediction (XGBoost 15m & 30m)
- [x] FastAPI backend with end-to-end pipeline & SQLite dispatch persistence
- [x] React + TypeScript + Leaflet + Recharts command dashboard
- [x] Azure Container Apps backend + Vercel frontend deployment

---

## Project Structure

```text
FloodSentinel/
├── api/
│   ├── main.py                      # FastAPI entrypoint, CORS, router registration
│   ├── config.py                    # Environment settings, model/dataset paths
│   ├── dependencies.py              # Thread-safe singleton ML model loaders
│   ├── storage.py                   # SQLite alert dispatch persistence
│   ├── schemas/api_models.py        # Pydantic request/response contracts
│   └── routes/
│       ├── health.py                # GET /api/health
│       ├── blockage.py              # YOLOv8 upload & sample CCTV endpoints
│       ├── rainfall.py              # Rainfall subdivision & forecast endpoints
│       ├── overflow.py              # Sensor overflow onset endpoint
│       ├── alerts.py                # Risk ranking & dispatch CRUD endpoints
│       ├── pipeline.py              # POST /api/pipeline/assess (end-to-end)
│       └── demo.py                  # GET /api/demo/risk (10 synthetic catchments)
├── src/floodsentinel/
│   ├── estimate_occlusion.py        # Occlusion % calculation & YOLO inference
│   ├── train.py / batch_inference.py / plot_results.py
│   ├── models/
│   │   ├── rainfall_predictor.py    # XGBoost + Keras LSTM rainfall predictor
│   │   └── evaluate_rainfall.py
│   └── risk/
│       ├── overflow_predictor.py    # XGBoost 15m/30m overflow classifier
│       ├── rainfall_normalizer.py   # Empirical rainfall percentile normalizer
│       ├── risk_fusion.py           # Weighted multi-modal fusion engine
│       ├── risk_ranker.py           # Site ranking & explanation generator
│       └── schemas.py
├── frontend/
│   ├── src/
│   │   ├── pages/                   # Overview, Sites, Alerts, Fusion, Blockage,
│   │   │                            # Rainfall, Overflow, Demo, About
│   │   ├── components/              # Charts, FloodMap, SiteDetailModal, UI widgets
│   │   ├── data/fallbackDemoData.ts # Fallback simulation data matching live schema
│   │   ├── hooks/                   # useApiHealth, useDemoRisk
│   │   ├── services/api.ts          # Typed API client
│   │   └── test/                    # Vitest + React Testing Library specs
│   ├── vercel.json                  # Vercel /api rewrite to Azure backend
│   └── vite.config.ts               # Local /api proxy to http://localhost:8000
├── models/                          # Saved XGBoost, LSTM, scalers & encoders
├── runs/detect/
│   ├── occlusion_results.csv        # Precomputed sample CCTV occlusion table
│   ├── flood_sentinels_optimized_m-4/weights/best.pt
│   └── flood_sentinels_v3/weights/best.pt
├── Yolo Dataset/test/images/        # 98 sample CCTV test frames for live inspection & demo
├── data/floodsentinel.db            # SQLite dispatch state database
├── scripts/demo_risk_fusion.py      # CLI risk fusion demonstration
├── tests/                           # Pytest suite (API, occlusion, risk fusion)
├── Dockerfile                       # Single-worker CPU container for Azure
├── .dockerignore                    # Slim build context (keeps weights & test frames)
├── vercel.json                      # Root Vercel /api rewrite to Azure backend
└── .github/workflows/ci.yml         # Ruff & Black CI workflow
```

---

## Local Development Setup

### Prerequisites
- Python `3.10+`
- Node.js + `pnpm` (or `npm`)

### 1. Clone & Install Python Dependencies
```bash
git clone https://github.com/krishnagupta2107/FloodSentinel.git
cd FloodSentinel
python -m venv venv
```

Activate the virtual environment:
```powershell
# Windows PowerShell
.\venv\Scripts\Activate.ps1
```
```bash
# Linux / macOS
source venv/bin/activate
```

Install dependencies:
```bash
pip install -r requirements.txt
```

### 2. Start the FastAPI Backend (Terminal 1)
```powershell
# Windows (explicit venv python works even if Scripts wrappers are not activated)
.\venv\Scripts\python.exe -m uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```
```bash
# Linux / macOS
uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

Interactive OpenAPI docs:
- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

### 3. Start the React Dashboard (Terminal 2)
```bash
cd frontend
pnpm install
pnpm run dev
```

Dashboard runs at `http://localhost:5173` and proxies `/api/*` requests to `http://localhost:8000` via `frontend/vite.config.ts`.

### 4. CLI Scripts & Tests
```bash
# Run multi-modal risk fusion CLI demo
python scripts/demo_risk_fusion.py

# Run rainfall evaluation
python -m src.floodsentinel.models.evaluate_rainfall

# Run YOLO occlusion inference on a single image
python src/floodsentinel/estimate_occlusion.py "path/to/drain.jpg"

# Backend tests & lint
pytest
ruff check .
black --check .

# Frontend tests & production build
cd frontend
pnpm test
pnpm run build
```

---

## REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Service metadata & endpoint directory |
| `GET` | `/api/health` | Service status & on-disk model readiness (`blockage`, `rainfall`, `overflow`, `fusion`) |
| `POST` | `/api/blockage/detect` | Upload a CCTV image (`multipart/form-data`) for live YOLOv8m detection & base64 overlay |
| `GET` | `/api/blockage/samples` | List sample CCTV test frames (`Yolo Dataset/test/images/`) |
| `POST` | `/api/blockage/detect-sample` | Run live YOLOv8m inference on a sample test image |
| `GET` | `/api/blockage/sample-image/{image_name}` | Serve raw sample CCTV test image |
| `GET` | `/api/risk/subdivisions` | List supported meteorological subdivisions |
| `POST` | `/api/risk/predict` | Next-month rainfall forecast (`XGBoost + LSTM`) from 12-month sequence |
| `POST` | `/api/risk/overflow` | 15-min & 30-min drain overflow onset probabilities from sensor telemetry |
| `POST` | `/api/alerts/rank` | Multi-modal risk scoring & priority ranking across multiple sites |
| `GET` | `/api/alerts/dispatch` | Fetch persisted crew dispatch / acknowledgement records |
| `POST` | `/api/alerts/dispatch/{site_id}` | Persist crew dispatch / acknowledgement state in SQLite |
| `DELETE` | `/api/alerts/dispatch/{site_id}` | Clear dispatch state for a site |
| `POST` | `/api/pipeline/assess` | Single-request end-to-end Model 1 + Model 2 + Model 3 + Fusion pipeline |
| `GET` | `/api/demo/risk` | Synthetic 10-catchment (`SITE_CATCH_001`…`010`) multi-modal risk demonstration |

### Example Requests

#### Rainfall Forecasting (`POST /api/risk/predict`)
```bash
curl -X POST "http://localhost:8000/api/risk/predict" \
     -H "Content-Type: application/json" \
     -d '{
       "subdivision": "ANDAMAN & NICOBAR ISLANDS",
       "target_month": 1,
       "rainfall_lags": [10.0, 20.0, 15.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0, 110.0]
     }'
```

#### Overflow Prediction (`POST /api/risk/overflow`)
```bash
curl -X POST "http://localhost:8000/api/risk/overflow" \
     -H "Content-Type: application/json" \
     -d '{
       "water_level_cm": 85.0,
       "rise_rate_cm_per_15min": 6.0,
       "rainfall_mm_per_hr": 25.0,
       "cumulative_rain_6hr_mm": 50.0,
       "cumulative_rain_24hr_mm": 100.0,
       "pipe_diameter_mm": 600.0,
       "pipe_material": "Concrete",
       "pipe_slope": 0.02,
       "elevation_m": 10.0,
       "month": 7
     }'
```

---

## Environment Variables & Deployment (Azure + Vercel)

### Backend Environment Variables (`api/config.py`)

| Variable | Default | Description |
|---|---|---|
| `API_HOST` | `0.0.0.0` | API bind address |
| `PORT` / `API_PORT` | `8000` | Listening port |
| `CORS_ORIGINS` | `localhost:3000/5173`, `flood-sentinel-psi.vercel.app` | Comma-separated allowed CORS origins (`*.vercel.app` regex also enabled) |
| `ENVIRONMENT` | `development` | Runtime environment (`production` on Azure) |
| `YOLO_MODEL_PATH` | `runs/detect/flood_sentinels_optimized_m-4/weights/best.pt` | Override path to YOLO weights |
| `SAMPLE_IMAGES_DIR` | `Yolo Dataset/test/images` | Override sample CCTV images directory |
| `FLOODSENTINEL_DB_PATH` | `data/floodsentinel.db` | SQLite database path for alert dispatches |

### Deploying Backend to Azure Container Apps

Loading **PyTorch + YOLOv8m + TensorFlow CPU + XGBoost + OpenCV** exceeds 512 MB free-tier limits (such as Render Free). The included `Dockerfile` and `.dockerignore` package the backend, trained models, and all 98 sample CCTV frames for **Azure Container Apps (`1.0 vCPU`, `2.0 Gi` RAM)**:

```powershell
$RG = "floodsentinel-rg"
$LOC = "centralindia"
$ACR = "floodsentinelacr"
$ENV_NAME = "floodsentinel-env"
$APP_NAME = "floodsentinel-api"

az group create --name $RG --location $LOC
az acr create --resource-group $RG --name $ACR --sku Basic --admin-enabled true
az acr build --registry $ACR --image floodsentinel-api:v1 .

$ACR_USER = az acr credential show --name $ACR --query username -o tsv
$ACR_PASS = az acr credential show --name $ACR --query "passwords[0].value" -o tsv

az containerapp env create --name $ENV_NAME --resource-group $RG --location $LOC
az containerapp create `
  --name $APP_NAME `
  --resource-group $RG `
  --environment $ENV_NAME `
  --image "$ACR.azurecr.io/floodsentinel-api:v1" `
  --registry-server "$ACR.azurecr.io" `
  --registry-username $ACR_USER `
  --registry-password $ACR_PASS `
  --target-port 8000 `
  --ingress external `
  --cpu 1.0 `
  --memory 2.0Gi `
  --min-replicas 1 `
  --max-replicas 2 `
  --env-vars ENVIRONMENT=production PORT=8000
```

### Connecting Vercel Frontend

- Both `vercel.json` and `frontend/vercel.json` rewrite `/api/:path*` to the Azure Container Apps backend (`https://floodsentinel-api.ashycliff-ff7104f9.centralindia.azurecontainerapps.io/api/:path*`), so `VITE_API_BASE_URL` can remain unset on Vercel (same-origin `/api/*` requests).
- If hosting the frontend outside Vercel (without proxy rewrites) or pointing local Vite directly at Azure, set:
  ```env
  VITE_API_BASE_URL=https://floodsentinel-api.ashycliff-ff7104f9.centralindia.azurecontainerapps.io
  ```

---

## Demo Mode & Provenance Notes

- **Synthetic Catchment Bindings:** `GET /api/demo/risk` evaluates 10 synthetic scenario catchments (`SITE_CATCH_001` through `SITE_CATCH_010`) pairing real sample CCTV frames from `Yolo Dataset/test/images/` with live XGBoost + LSTM predictions.
- **Simulated Map Coordinates:** Coordinates shown in `FloodMap` are simulated visualization offsets rather than live municipal GIS coordinates.
- **Production Integration:** Bind real IoT telemetry streams and municipal GIS site IDs to `POST /api/alerts/rank` or `POST /api/pipeline/assess`.

---

## References

1. Jocher, G. et al. (2023). *YOLO by Ultralytics*. https://github.com/ultralytics/ultralytics
2. *Storm Drain Model Dataset* — Roboflow, CC BY 4.0. https://universe.roboflow.com/cv-revvg/storm-drain-model-cjhye
3. *Rainfall in India* — Kaggle. https://www.kaggle.com/datasets/rajanand/rainfall-in-india

---

## License

Code: [MIT](LICENSE) · Dataset: CC BY 4.0 (Roboflow)
