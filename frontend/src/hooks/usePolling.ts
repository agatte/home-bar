import { useCallback, useEffect, useState } from 'react';
import api from '../lib/api';

type Result<T> = { path: string; data: T | null; error: string | null; revision: number };

export function usePolling<T>(path: string, intervalMs = 5000, enabled = true) {
  const [result, setResult] = useState<Result<T> | null>(null);
  const [revision, refresh] = useState(0);
  const refetch = useCallback(() => refresh(n => n + 1), []);
  const activePath = enabled ? path : '';

  useEffect(() => {
    if (!activePath) return;
    let disposed = false;
    let timer: ReturnType<typeof setTimeout>;
    async function read() {
      try {
        const data = await api.get<T>(activePath);
        if (!disposed) setResult({ path: activePath, data, error: null, revision });
      } catch (err) {
        const error = err instanceof Error ? err.message : 'Unable to connect';
        if (!disposed) setResult(old => ({
          path: activePath, data: old?.path === activePath ? old.data : null, error, revision,
        }));
      } finally {
        if (!disposed && intervalMs > 0) timer = setTimeout(read, intervalMs);
      }
    }
    void read();
    return () => { disposed = true; clearTimeout(timer); };
  }, [activePath, intervalMs, revision]);

  const current = activePath && result?.path === activePath ? result : null;
  return { data: current?.data ?? null, error: current?.error ?? null, loading: !!activePath && !current,
    refreshing: !!activePath && current?.revision !== revision, refetch };
}
