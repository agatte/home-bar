import { Link, useOutletContext } from 'react-router-dom';
import type { usePartyMode } from '../hooks/usePartyMode';
import { usePolling } from '../hooks/usePolling';
import type { Order } from '../types';
import Icon from './Icon';

const labels = { pending: 'Waiting', making: 'Making', ready: 'Ready' } as const;

export default function ServiceSummary() {
  const party = useOutletContext<ReturnType<typeof usePartyMode>>();
  const live = party.active && !party.error;
  const { data, loading, error } = usePolling<{ orders: Order[] }>('/api/orders/queue', 5000, live);
  if (!live) return (
    <aside className="bar-service">
      {party.loading ? 'Checking party status…' : party.error ?
        <button onClick={party.refetch}>Party status unavailable · Retry</button> : <>
          <h2>Hosting tonight?</h2>
          <p>Choose drinks here, then invite guests through HomeHub.</p>
          <Link className="bar-btn primary" to="/plan">Plan a party →</Link>
        </>}
    </aside>
  );
  const orders = (data?.orders ?? []).filter(o => o.session_id === party.session?.id && o.status in labels);
  return (
    <aside className="bar-service">
      <Link to="/orders" className="flex justify-between items-center min-h-11">
        <h2>Order queue</h2><span className="bar-label"><Icon name="bell" />
          {loading || error ? 'Orders' : orders.length + ' open'} ›</span>
      </Link>
      {error ? <p role="alert">Queue unavailable. Retrying…</p> : loading ? <p>Loading orders…</p> : <>
        <div className="bar-counts">
          {Object.entries(labels).map(([key, label]) =>
            <span key={key}><b>{orders.filter(o => o.status === key).length}</b> {label}</span>)}
        </div>
        {orders.slice(0, 4).map(o =>
          <Link className="bar-job" key={o.id} to={'/bartender?ticket=' + o.id}>
            <span>#{o.id}</span><span className="flex-1"><strong>{o.recipe_name}</strong><small>{o.guest_name}</small></span>
            <span>{labels[o.status as keyof typeof labels]}</span> ›
          </Link>)}
      </>}
      <Link className="bar-btn primary" to="/bartender">Open bartender →</Link>
    </aside>
  );
}
