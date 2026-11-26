import { useState, useCallback, useEffect } from 'react';
import { api } from '../services/api';
import type { DemoRiskResponse } from '../types/api';
import { FALLBACK_DEMO_DATA } from '../data/fallbackDemoData';

export function useDemoRisk() {
  const [data, setData] = useState<DemoRiskResponse>(FALLBACK_DEMO_DATA);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await api.demoRisk();
      if (resp?.ranked_sites?.length > 0) {
        setData(resp);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load demo data');
      // Keep rich fallback simulation data so the UI is never blank
      setData(FALLBACK_DEMO_DATA);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return { data, loading, error, load };
}
