import { useRef } from 'react';
import { Link } from 'react-router-dom';
import type { Service } from '../hooks/useService';
import { ticketKey, timerText } from '../lib/prep';
import type { Order } from '../types';
import '../service.css';

type Props = { service: Service; order: Order };

export function OrderActions({ service, order }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const action = order.status === 'pending' ? 'Start making' : order.status === 'making' ? 'Mark ready' : 'Serve';
  return <div className="service-actions">
    <button className="bar-btn primary" disabled={service.blocked}
      onClick={() => service.change(order)}>{action}</button>
    <button className="cancel-ticket" disabled={service.blocked}
      onClick={() => dialog.current?.showModal()}>Cancel</button>
    <dialog className="cancel-dialog" ref={dialog} aria-label="Confirm cancellation">
      <h2>Cancel ticket #{order.id}?</h2>
      <p>{order.recipe_name} for {order.guest_name}</p>
      <p>This closes the ticket without deducting stock.</p>
      <button className="bar-btn primary" onClick={() => dialog.current?.close()}>Keep order</button>
      <button className="cancel-ticket" disabled={service.blocked}
        onClick={() => { dialog.current?.close(); void service.change(order, true); }}>Confirm cancellation</button>
    </dialog>
  </div>;
}

export function TicketTime({ service, order }: Props) {
  const start = (order.status === 'making' && order.started_at) || order.created_at;
  if (!start) return null;
  const timestamp = Date.parse(/Z$|[+-]\d\d:\d\d$/.test(start) ? start : start + 'Z');
  const minutes = Math.max(0, Math.floor((service.now - timestamp) / 60000));
  return <time dateTime={start}>{minutes ? minutes + ' min' : 'Just now'}</time>;
}

export function TicketTimers({ service, order }: Props) {
  return Object.entries(service.progress).map(([key, step]) =>
    key.startsWith(ticketKey(order)) && step.label && order.status === 'making'
      ? <span className="timer-summary" key={key}>{step.label} · {step.paused ? 'Paused ' : ''}{timerText(step, service.now)}</span>
      : null);
}

export function ServiceStatus({ service }: { service: Service }) {
  const { queue, failure, notice, orders } = service;
  return <>
    {queue.loading && <p role="status">Loading orders…</p>}
    {queue.error && <p role="alert" className="service-error">Queue unavailable. Last known tickets are read-only.
      <button className="bar-link" onClick={queue.refetch}>Retry now</button></p>}
    {failure && <p role="alert" className="service-error">{failure}</p>}
    <p className="service-notice" role="status">{notice}</p>
    <div className="timer-alerts" aria-live="polite">
      {orders.filter(o => o.status === 'making').map(order => {
        const finished = Object.entries(service.progress).filter(([key, step]) =>
          key.startsWith(ticketKey(order)) && step.checked && step.label);
        return finished.length ? <Link key={order.id} to={'/bartender?ticket=' + order.id}>
          #{order.id} · {order.guest_name} · {finished.map(([, step]) => step.label).join(', ')} done ›
        </Link> : null;
      })}
    </div>
    {!queue.loading && !queue.error && !orders.length && <section className="queue-empty">
      <h2>All caught up</h2>
      <p>New orders will appear here while the bar is open.</p>
      <Link className="bar-link" to="/settings">Party settings →</Link>
    </section>}
  </>;
}
