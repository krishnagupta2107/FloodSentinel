import type { ReactNode } from 'react';

interface PageHeroProps {
  kicker?: string;
  title: string;
  subtitle?: string;
  actions?: ReactNode;
}

export function PageHero({ kicker, title, subtitle, actions }: PageHeroProps) {
  return (
    <div className="page-hero">
      <span className="editorial-corner-cross top-left" aria-hidden="true">+</span>
      <span className="editorial-corner-cross top-right" aria-hidden="true">+</span>
      <div>
        {kicker && (
          <div className="page-kicker">
            <span>{kicker}</span>
            <span className="editorial-tick">©2026 // 20'</span>
          </div>
        )}
        <h1 className="page-display">{title}</h1>
        {subtitle && <p className="page-lede">{subtitle}</p>}
      </div>
      {actions && <div className="page-hero-actions">{actions}</div>}
    </div>
  );
}
