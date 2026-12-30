import type { PartyState } from '../types';
import { usePolling } from './usePolling';

export function usePartyMode() {
  const { data, ...request } = usePolling<PartyState>('/api/party', 10000);
  return { ...request, ...(data ?? { active: false, session: null, venmo_username: null, last_call: false }) };
}
