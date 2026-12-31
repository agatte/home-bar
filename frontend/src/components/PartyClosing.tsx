import { useRef, useState } from 'react';
import api from '../lib/api';
import type { usePartyMode } from '../hooks/usePartyMode';

export default function PartyClosing({ party }: { party: ReturnType<typeof usePartyMode> }) {
  const [actionError, setActionError] = useState('');
  const endDialog = useRef<HTMLDialogElement>(null);
  const counts = party.session?.order_counts;
  const open = (counts?.pending ?? 0) + (counts?.making ?? 0) + (counts?.ready ?? 0);
  const [activating, setActivating] = useState(false);

  const partyAction = async (action: string, body?: unknown) => {
    setActivating(true);
    setActionError('');
    try {
      await api.post(`/api/party/${action}`, body);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Could not update party');
    } finally {
      party.refetch();
      setActivating(false);
    }
  };

  return <>
    {actionError && <p role="alert">{actionError}</p>}
    <div className="flex gap-3">
      <button
        disabled={activating || !!party.error || party.refreshing || party.last_call} onClick={() => partyAction('last-call?session_id=' + party.session?.id)}
        className="flex-1 py-3 rounded-xl text-sm font-medium cursor-pointer transition-all border"
        style={{ borderColor: 'var(--gold-border)', color: 'var(--gold)', background: 'var(--gold-dim)' }}
      >
        {party.last_call ? 'Last Call in progress' : 'Last Call (15 min)'}
      </button>
      <button
        disabled={activating || !!party.error || party.refreshing} onClick={() => endDialog.current?.showModal()}
        className="flex-1 py-3 rounded-xl text-sm font-medium cursor-pointer transition-all border"
        style={{ borderColor: '#ef444440', color: '#ef4444', background: 'rgba(239,68,68,0.05)' }}
      >
        End Party
      </button>
      <dialog key={party.session?.id} ref={endDialog} className="cancel-dialog" aria-labelledby="end-title">
        <h2 id="end-title">End {party.session?.name}?</h2>
        <p>{open} open {open === 1 ? 'ticket' : 'tickets'}. Ending the party cancels all unfinished orders, including any that arrive now.</p>
        <p>Music and Social stay under HomeHub control.</p>
        <button className="bar-btn primary" onClick={() => endDialog.current?.close()}>Keep party open</button>
        <button className="cancel-ticket" disabled={activating || !!party.error || party.refreshing} onClick={() => {
          endDialog.current?.close();
          void partyAction('deactivate?session_id=' + party.session?.id);
        }}>End party and close orders</button>
      </dialog>
    </div>
  </>;
}
