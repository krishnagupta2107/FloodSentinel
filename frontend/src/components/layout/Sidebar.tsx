import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard, Layers, ShieldAlert, Activity,
  Camera, CloudRain, Waves, FlaskConical, Info, X
} from 'lucide-react';

interface SidebarProps {
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
}

const operations = [
  { label: 'Overview', to: '/', icon: LayoutDashboard },
  { label: 'Catchments', to: '/sites', icon: Layers },
  { label: 'Incidents', to: '/alerts', icon: ShieldAlert },
];

const intelligence = [
  { label: 'Risk Fusion', to: '/fusion', icon: Activity },
  { label: 'CCTV Blockage', to: '/blockage', icon: Camera },
  { label: 'Overflow', to: '/overflow', icon: Waves },
  { label: 'Rainfall', to: '/rainfall', icon: CloudRain },
];

const lab = [
  { label: 'Demo Lab', to: '/demo', icon: FlaskConical },
  { label: 'Architecture', to: '/about', icon: Info },
];

export function Sidebar({ mobileOpen = false, onCloseMobile }: SidebarProps) {
  return (
    <>
      {mobileOpen && (
        <div
          className="sidebar-backdrop"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}

      <aside className={`sidebar ${mobileOpen ? 'mobile-open' : ''}`}>
        <div className="sidebar-logo">
          <div className="sidebar-logo-icon" aria-hidden="true">
            <svg width="18" height="18" viewBox="0 0 32 32" fill="none">
              <path d="M16 4C11 4 7 9 7 14c0 6 9 14 9 14s9-8 9-14c0-5-4-10-9-10z" fill="white" fillOpacity="0.95"/>
              <path d="M9 22c2-1 3.5 1 5.5 0s3-2 5-1 2.5 1.5 3.5 1" stroke="white" strokeWidth="1.5" strokeLinecap="round" strokeOpacity="0.75"/>
            </svg>
          </div>
          <div className="sidebar-logo-text">
            <strong>FloodSentinel</strong>
            <span>Urban hydrology OS</span>
          </div>
          {mobileOpen && (
            <button
              type="button"
              className="mobile-close-btn"
              onClick={onCloseMobile}
              aria-label="Close navigation"
            >
              <X size={18} />
            </button>
          )}
        </div>

        <nav className="sidebar-nav">
          <NavGroup label="Operations" items={operations} onClose={onCloseMobile} />
          <NavGroup label="Intelligence" items={intelligence} onClose={onCloseMobile} />
          <NavGroup label="Studio" items={lab} onClose={onCloseMobile} />
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-footer-kicker">Inference stack</div>
          <div className="sidebar-footer-models">YOLOv8 · XGBoost · LSTM</div>
          <div className="sidebar-footer-note">Multi-modal fusion live</div>
        </div>
      </aside>
    </>
  );
}

function NavGroup({
  label,
  items,
  onClose,
}: {
  label: string;
  items: { label: string; to: string; icon: typeof LayoutDashboard }[];
  onClose?: () => void;
}) {
  return (
    <div className="nav-group">
      <div className="nav-section-label">{label}</div>
      {items.map(({ label: itemLabel, to, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          end={to === '/'}
          className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
          onClick={onClose}
        >
          <Icon className="nav-icon" size={16} />
          <span>{itemLabel}</span>
        </NavLink>
      ))}
    </div>
  );
}
