import { usePolling } from './usePolling';

export function useApi<T>(path: string) {
  return usePolling<T>(path, 0);
}
