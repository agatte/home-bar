import { useState } from 'react';
import { useApi } from './useApi';
import api from '../lib/api';

export function useShopping() {
  const { data, error, refetch, loading } = useApi<{items: {id: number; name: string}[]}>('/api/preferences/shopping');
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState(false);
  const items = data?.items ?? [];
  async function change(id: number, saved: boolean) {
    setBusy(true);
    setFailure(false);
    try {
      await api.put('/api/preferences/shopping/' + id + '?saved=' + saved);
      refetch();
    } catch { setFailure(true); }
    finally { setBusy(false); }
  }
  return { items, error, loading, refetch, busy, change, failure };
}
