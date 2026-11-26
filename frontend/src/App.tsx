import { useState } from 'react';
import { Routes, Route, useLocation } from 'react-router-dom';
import { Sidebar } from './components/layout/Sidebar';
import { TopBar } from './components/layout/TopBar';
import { OverviewPage } from './pages/OverviewPage';
import { SitesPage } from './pages/SitesPage';
import { AlertsPage } from './pages/AlertsPage';
import { FusionPage } from './pages/FusionPage';
import { BlockagePage } from './pages/BlockagePage';
import { RainfallPage } from './pages/RainfallPage';
import { OverflowPage } from './pages/OverflowPage';
import { DemoPage } from './pages/DemoPage';
import { AboutPage } from './pages/AboutPage';
import { useApiHealth } from './hooks/useApiHealth';

const ROUTE_INFO: Record<string, { title: string; subtitle: string }> = {
  '/': {
    title: 'Situation Room',
    subtitle: 'Live multi-modal flood priority',
  },
  '/sites': {
    title: 'Catchment Directory',
    subtitle: 'Drainage nodes and telemetry inventory',
  },
  '/alerts': {
    title: 'Incident Dispatch',
    subtitle: 'High-severity events and field protocol',
  },
  '/fusion': {
    title: 'Risk Fusion',
    subtitle: 'YOLO · overflow · rainfall composite rank',
  },
  '/blockage': {
    title: 'CCTV Blockage',
    subtitle: 'YOLOv8m drain grate occlusion detector',
  },
  '/rainfall': {
    title: 'Rainfall Forecast',
    subtitle: 'Subdivision LSTM + XGBoost ensemble',
  },
  '/overflow': {
    title: 'Overflow Onset',
    subtitle: 'XGBoost sensor telemetry classifier',
  },
  '/demo': {
    title: 'Demo Laboratory',
    subtitle: 'Synthetic 10-site fusion scenario',
  },
  '/about': {
    title: 'Architecture',
    subtitle: 'Models, provenance, operational bounds',
  },
};

export function App() {
  const { status, health, retry } = useApiHealth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();

  const currentInfo = ROUTE_INFO[location.pathname] ?? {
    title: 'FloodSentinel',
    subtitle: 'Urban flood risk intelligence',
  };

  return (
    <div className="app-shell">
      <div className="app-atmosphere" aria-hidden="true" />
      <Sidebar
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="main-content">
        <TopBar
          title={currentInfo.title}
          subtitle={currentInfo.subtitle}
          status={status}
          health={health}
          onRetry={retry}
          onOpenMobile={() => setMobileOpen(true)}
        />

        <main className="content-body">
          <Routes>
            <Route path="/" element={<OverviewPage status={status} health={health} onRetry={retry} />} />
            <Route path="/sites" element={<SitesPage />} />
            <Route path="/alerts" element={<AlertsPage />} />
            <Route path="/fusion" element={<FusionPage />} />
            <Route path="/blockage" element={<BlockagePage />} />
            <Route path="/rainfall" element={<RainfallPage />} />
            <Route path="/overflow" element={<OverflowPage />} />
            <Route path="/demo" element={<DemoPage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="*" element={<OverviewPage status={status} health={health} onRetry={retry} />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}

export default App;
