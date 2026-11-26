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
      <div>
        {kicker && <div className="page-kicker">{kicker}</div>}
        <h1 className="page-display">{title}</h1>
        {subtitle && <p className="page-lede">{subtitle}</p>}
      </div>
      {actions && <div className="page-hero-actions">{actions}</div>}
    </div>
  );
}
