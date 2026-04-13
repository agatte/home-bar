import { useCallback, useEffect, useState } from 'react';
import type { PartyState } from '../types';
import api from '../lib/api';

export function usePartyMode() {
  const [state, setState] = useState<PartyState>({ active: false, session: null, venmo_username: null });
  const [loading, setLoading] = useState(true);

  const refetch = useCallback(() => {
    api.get<PartyState>('/api/party')
      .then(setState)
      .catch(() => setState({ active: false, session: null, venmo_username: null }))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    refetch();
    // Poll every 10s for party state changes
    const interval = setInterval(refetch, 10000);
    return () => clearInterval(interval);
  }, [refetch]);

  return { ...state, loading, refetch };
}
