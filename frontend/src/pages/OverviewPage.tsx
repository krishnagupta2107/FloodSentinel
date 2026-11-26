import { useEffect, useState } from 'react';
import {
  Activity, CloudRain, Waves, AlertTriangle,
  XCircle, Eye, ShieldAlert, RefreshCw, MapPin, ListFilter
} from 'lucide-react';
import type { ApiStatus, HealthResponse, DemoRiskResponse, SiteRankOutput } from '../types/api';
import { api } from '../services/api';
import { DemoBanner } from '../components/ui/DemoBanner';
import { RiskBarChart } from '../components/charts/RiskBarChart';
import { RiskTable } from '../components/ui/RiskTable';
import { FloodMap } from '../components/map/FloodMap';
import { SiteDetailModal } from '../components/dashboard/SiteDetailModal';
import { scorePercent } from '../utils/risk';
import { FALLBACK_DEMO_DATA } from '../data/fallbackDemoData';

interface OverviewProps {
  status: ApiStatus;
  health: HealthResponse | null;
  onRetry?: () => void;
}

export function OverviewPage({ status, health, onRetry }: OverviewProps) {
  const [demo, setDemo] = useState<DemoRiskResponse>(FALLBACK_DEMO_DATA);
  const [loadingDemo, setLoadingDemo] = useState(false);
  const [selectedSite, setSelectedSite] = useState<SiteRankOutput | null>(null);
  const [viewTab, setViewTab] = useState<'map' | 'chart'>('map');

  const loadData = () => {
    setLoadingDemo(true);
    api.demoRisk()
      .then((data) => {
        if (data?.ranked_sites?.length > 0) {
          setDemo(data);
        }
      })
      .catch(() => {
        // Retain fallback demonstration data so the UI remains interactive
        setDemo(FALLBACK_DEMO_DATA);
      })
      .finally(() => setLoadingDemo(false));
  };

  useEffect(() => {
    loadData();
  }, [status]);

  const sites = demo?.ranked_sites ?? [];
  const critical = sites.filter((s) => s.risk_level === 'CRITICAL').length;
  const high = sites.filter((s) => s.risk_level === 'HIGH').length;
  const criticalOrHigh = critical + high;

  const maxScore = sites.length > 0 ? Math.max(...sites.map((s) => s.composite_risk_score ?? s.risk_score ?? 0)) : 0;
  const topSite = sites.length > 0 ? sites[0] : null;

  const avgRainfallScore = sites.length > 0
    ? sites.reduce((acc, s) => acc + (s.rainfall_score ?? 0), 0) / sites.length
    : 0;

  const avgOverflowScore = sites.length > 0
    ? sites.reduce((acc, s) => acc + (s.overflow_score ?? 0), 0) / sites.length
    : 0;

  const blockageAlerts = sites.filter((s) => (s.blockage_score ?? 0) >= 0.5).length;

  const peakTone = maxScore >= 0.8 ? 'critical' : maxScore >= 0.6 ? 'high' : 'calm';

  return (
    <div className="page-scroll fade-in">
      {demo?.is_demo_data && <DemoBanner message={demo.demo_warning} />}

      <section className="situation-hero">
        <div className="editorial-corner-cross top-left" aria-hidden="true">+</div>
        <div className="editorial-corner-cross top-right" aria-hidden="true">+</div>
        <div className="situation-copy">
          <p className="page-kicker">
            <span>Command overview · flood risk intelligence</span>
            <span className="editorial-tick">©2026 // 20'</span>
          </p>
          <h1 className="page-display">
            Watch the catchment
            <em> before it overflows.</em>
          </h1>
          <p className="page-lede">
            Multi-modal fusion of YOLOv8 blockage, IoT overflow telemetry, and rainfall
            forecasting — ranked for municipal dispatch.
          </p>
          <div className="situation-actions">
            {status === 'offline' && onRetry && (
              <button type="button" className="btn btn-primary" onClick={onRetry}>
                <RefreshCw size={13} /> Reconnect API
              </button>
            )}
            <button
              type="button"
              className="btn btn-ghost"
              onClick={loadData}
              disabled={loadingDemo}
              title="Refresh simulation data"
            >
              <RefreshCw size={13} className={loadingDemo ? 'spin' : ''} />
              Refresh
            </button>
          </div>
        </div>

        <div className={`peak-orb peak-${peakTone}`}>
          <div className="peak-orb-ring" />
          <div className="peak-orb-inner">
            <span className="peak-label">Peak composite</span>
            <span className="peak-value">{sites.length > 0 ? scorePercent(maxScore) : '—'}</span>
            <span className="peak-site">{topSite ? topSite.site_id : 'No active alerts'}</span>
          </div>
        </div>
      </section>

      <div className="editorial-giant-watermark" aria-hidden="true">
        SENTINEL
      </div>

      <div className="grid-6">
        <KpiCard
          label="Overall Risk"
          value={sites.length > 0 ? scorePercent(maxScore) : '—'}
          sub={topSite ? `Peak: ${topSite.site_id}` : 'No active alerts'}
          accent={maxScore >= 0.8 ? 'accent-red' : maxScore >= 0.6 ? 'accent-orange' : 'accent-blue'}
          icon={<AlertTriangle size={16} color={maxScore >= 0.8 ? '#ff6b6b' : '#7dd3fc'} />}
        />
        <KpiCard
          label="Critical / High Alerts"
          value={loadingDemo ? '…' : String(criticalOrHigh)}
          sub={`${critical} critical, ${high} high`}
          accent="accent-red"
          icon={<ShieldAlert size={16} color="#ff6b6b" />}
        />
        <KpiCard
          label="Monitored Sites"
          value={loadingDemo ? '…' : String(sites.length)}
          sub={demo?.is_demo_data ? 'Simulation Catchments' : 'Active telemetry sites'}
          accent="accent-cyan"
          icon={<Activity size={16} color="var(--accent-cyan)" />}
        />
        <KpiCard
          label="Forecast Rainfall"
          value={loadingDemo ? '…' : `${(avgRainfallScore * 100).toFixed(0)}%`}
          sub="Mean regional impact"
          accent="accent-teal"
          icon={<CloudRain size={16} color="var(--accent-teal)" />}
        />
        <KpiCard
          label="Overflow Risk"
          value={loadingDemo ? '…' : `${(avgOverflowScore * 100).toFixed(0)}%`}
          sub="Mean onset probability"
          accent="accent-orange"
          icon={<Waves size={16} color="#f0a36b" />}
        />
        <KpiCard
          label="Blockage Alerts"
          value={loadingDemo ? '…' : String(blockageAlerts)}
          sub="Drainage occlusions ≥50%"
          accent="accent-blue"
          icon={<Eye size={16} color="#8bb8ff" />}
        />
      </div>

      {status === 'offline' && (
        <div className="card offline-card">
          <XCircle size={38} color="#ff6b6b" className="mx-auto mb-3" />
          <h3 className="offline-title">API Backend Offline</h3>
          <p className="page-lede" style={{ margin: '0 auto 16px', maxWidth: 520 }}>
            Cannot connect to the FloodSentinel FastAPI server at <code className="mono text-cyan-400">http://localhost:8000</code>.
            Launch the backend to evaluate live or demo risk scenarios:
          </p>
          <pre className="offline-pre">
            uvicorn api.main:app --reload
          </pre>
          <div>
            <button type="button" className="btn btn-primary inline-flex" onClick={onRetry}>
              <RefreshCw size={13} /> Retry API Connection
            </button>
          </div>
        </div>
      )}

      {health && (
        <div className="card readiness-card">
          <div className="card-header">
            <div className="card-title">System Subsystem Readiness</div>
            <span className="text-xs text-muted font-mono">v{health.version}</span>
          </div>
          <div className="flex gap-4 flex-wrap">
            <ModelStatus label="Model 1: YOLOv8 Drainage Blockage" ready={Boolean(health.models.blockage)} icon={<Eye size={14} />} />
            <ModelStatus label="Model 2: XGBoost Sensor Overflow" ready={health.models.overflow} icon={<Waves size={14} />} />
            <ModelStatus label="Model 3: XGBoost + LSTM Rainfall" ready={health.models.rainfall} icon={<CloudRain size={14} />} />
            <ModelStatus label="Risk Fusion Prioritization Engine" ready={health.models.fusion} icon={<Activity size={14} />} />
          </div>
        </div>
      )}

      <div className="card canvas-card">
        <div className="card-header">
          <div className="flex items-center gap-2">
            <MapPin size={16} className="text-blue-400" />
            <span className="card-title">Geospatial Catchment Map & Priority Visualization</span>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              className={`filter-chip ${viewTab === 'map' ? 'active' : ''}`}
              onClick={() => setViewTab('map')}
            >
              Interactive Map
            </button>
            <button
              type="button"
              className={`filter-chip ${viewTab === 'chart' ? 'active' : ''}`}
              onClick={() => setViewTab('chart')}
            >
              Risk Bar Distribution
            </button>
          </div>
        </div>

        {viewTab === 'map' ? (
          <FloodMap
            sites={sites}
            selectedSiteId={selectedSite?.site_id}
            onSelectSite={(site) => setSelectedSite(site)}
            height={440}
          />
        ) : (
          <div className="p-4">
            <RiskBarChart sites={sites} />
          </div>
        )}
      </div>

      <div className="card">
        <div className="card-header">
          <div className="flex items-center gap-2">
            <ListFilter size={16} className="text-cyan-400" />
            <span className="card-title">Multi-Modal Risk Prioritization Queue</span>
          </div>
          <span className="text-xs text-muted">
            {sites.length} sites ranked by composite severity
          </span>
        </div>

        <RiskTable
          sites={sites}
          selectedSiteId={selectedSite?.site_id}
          onSelectSite={(site) => setSelectedSite(site)}
        />
      </div>

      {selectedSite && (
        <SiteDetailModal
          site={selectedSite}
          onClose={() => setSelectedSite(null)}
        />
      )}
    </div>
  );
}

function KpiCard({
  label,
  value,
  sub,
  accent,
  icon,
}: {
  label: string;
  value: string;
  sub: string;
  accent: string;
  icon: React.ReactNode;
}) {
  return (
    <div className={`stat-card ${accent}`}>
      <div className="flex justify-between items-start mb-2">
        <span className="stat-label">{label}</span>
        {icon}
      </div>
      <div className="stat-value">{value}</div>
      <div className="stat-sub">{sub}</div>
    </div>
  );
}

function ModelStatus({
  label,
  ready,
  icon,
}: {
  label: string;
  ready: boolean;
  icon: React.ReactNode;
}) {
  return (
    <div className="model-status">
      <span style={{ color: ready ? '#4ade80' : '#64748b' }}>{icon}</span>
      <span className="text-xs font-medium text-secondary flex-1">{label}</span>
      <span className={`model-ready-tag ${ready ? 'on' : 'off'}`}>
        {ready ? 'Ready' : 'Not Loaded'}
      </span>
    </div>
  );
}
